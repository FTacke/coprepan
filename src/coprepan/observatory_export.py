"""The export for the Panhispanic Media Corpus Observatory (``docs/architecture/OBSERVATORY_EXPORT_CONTRACT.md``).

CO.PRE.PAN owns its figures and counting rules; the Observatory (CO.RA.PAN) only shows what these files say. This module reads what
other producers already recorded -- the stock history, the intakes' states, receipts and units, the worker's status, the CSD manifests,
the backup records -- and writes three kinds of files below one directory, each atomically:

* ``coprepan_observatory_status.json`` -- everything but the CSD composition;
* ``composition/<key>.json`` -- the aggregate of one CSD perspective (a release, or the working state), computed only when its members or
  its layers are new;
* ``stock_series.json`` -- the export's own cache of the write-once stock snapshots.

Rules kept here: read-only on every source; no scan of the preservation ledger, the processing ledger, the discovery tables, the CSD
evidence or index, or the packs; no access to the PRESERVATION role (it is not even resolved); no network; no article text, title or URL.
A block that cannot be read says so (``available: false`` with its cause) and never stops the others; a missing value is ``null`` with a
reason beside it, never ``0``. The stock, the CSD working state and a release are three populations: nothing here adds them.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Iterable, Mapping
from urllib.parse import urlsplit

from . import naming, storage_roots
from .canonical import record_json, sha256_bytes, write_bytes_atomic

STATUS_SCHEMA = naming.schema_id("observatory-status", 1)
COMPOSITION_SCHEMA = naming.schema_id("observatory-composition", 1)
SERIES_SCHEMA = naming.schema_id("observatory-stock-series", 1)
QUALIFICATION_SCHEMA = naming.schema_id("observatory-qualification", 1)

DIRECTORY = "observatory"
STATUS_FILE = "coprepan_observatory_status.json"
SERIES_FILE = "stock_series.json"
COMPOSITION_DIRECTORY = "composition"
QUALIFICATION_PATH = "config/observatory/qualification.json"
EVIDENCE_KINDS = ("HUMAN_VALIDATION", "AGENT_REFERENCE", "TECHNICAL_CHECK", "OPERATOR_DECISION")
COMPOSER = "observatory-composer/3"                # how a composition is counted; a file of another composer is computed again
WORDS_BY_FORM_RULE = "phs-word-count/v1"           # the second, named count (docs/nlp/MORPH_POST_LAYER.md section 11): shown beside body_words, never as it
CSD_BACKUP_DIRECTORY = "csd_backup"                # beside the BACKUP root, never inside it (scripts/install_csd_tasks.ps1, D7)
RELEASE_SEAL_MAX_AGE_DAYS = 3650                   # a release is frozen: its seal still proves size and mtime of every object; its age is shown
WORKING_STATE = re.compile(r"^w-\d{8}T\d{6}$")
TAIL_BYTES = 256 * 1024

DEFINITIONS = {
    "counted_unit": "Body words: parser words (every token that is not punctuation) of the text type body, rule crosscorpus-token-denominator/v2.",
    "population": "Press articles with an accepted CORE decision; title, subtitle, subheading and caption words are counted apart and never added.",
    "stock": "The scientific stock: annotated CORE documents published in the current quarter and covered by no scientific hold, one per document id.",
    "working_state": "The CSD working state: the documents the scientific dataset binds now. It changes with the intake and is not citable.",
    "release": "A frozen CSD release: a fixed set of documents under a manifest digest. It is the citable population.",
    "raw_preserved": "Raw items promoted to the preservation root and read back there (RAW_PRESERVED).",
    "local_verified": "Raw items held in two verified local copies while the preservation share is away (LOCAL_VERIFIED); not yet preserved.",
}
REUSE_LIMITATION = ("Precision only, on few pairs judged by agent references: exact 7 of 7, near_identical 10 of 10, contained 10 of 10 (CPD-0055, "
                    "CPD-0060). No recall is claimed; pairs below the threshold can be the same text. The direction is the order of appearance in "
                    "this corpus, not a finding about origin. A document can stand in several classes: the classes are not to be added, the totals count each document once.")


class ExportRefused(RuntimeError):
    """The export may not run like this (an output directory inside a source, an unusable qualification table)."""


@dataclass(frozen=True)
class Roots:
    """Where the sources lie. An optional root that is ``None`` has its cause in ``reasons``; PRESERVATION is no field on purpose."""

    runtime: Path
    config: Path                                    # the checkout whose configuration production runs with
    spool: Path | None = None
    backup: Path | None = None
    csd_backup: Path | None = None
    reasons: Mapping[str, str] = field(default_factory=dict)

    def scrub(self, text: str) -> str:
        """A cause without a workstation path: every known root is replaced by its role."""
        for role, root in (("RUNTIME", self.runtime), ("CSD_BACKUP", self.csd_backup), ("BACKUP", self.backup), ("SPOOL", self.spool),
                           ("REPOSITORY", self.config)):
            for form in {str(root), Path(root).as_posix(), str(root).replace("\\", "\\\\")} if root else ():
                text = text.replace(form, role)
        return text


def resolve_roots(env: Mapping[str, str], checkout: Path, *, csd_backup: Path | None = None) -> Roots:
    """RUNTIME must answer; SPOOL and BACKUP may be away (their blocks then say why). Nothing is probed by writing, and PRESERVATION is
    neither resolved nor touched: the export works while the share is away."""
    runtime = storage_roots.resolve_root("RUNTIME", env=env, writable=False)
    found: dict[str, Path | None] = {}
    reasons: dict[str, str] = {}
    for role in ("SPOOL", "BACKUP"):
        try:
            found[role] = storage_roots.resolve_root(role, env=env, writable=False)
        except storage_roots.StorageRefusal as error:
            found[role], reasons[role] = None, str(error)
    if csd_backup is None and found["BACKUP"] is not None:
        csd_backup = found["BACKUP"].parent / CSD_BACKUP_DIRECTORY
    if csd_backup is None:
        reasons["CSD_BACKUP"] = "it lies beside the BACKUP root: " + reasons["BACKUP"]
    elif not csd_backup.is_dir():
        csd_backup, reasons["CSD_BACKUP"] = None, f"no directory {CSD_BACKUP_DIRECTORY} beside the BACKUP root"
    return Roots(runtime, Path(checkout), found["SPOOL"], found["BACKUP"], csd_backup, reasons)


def output_directory(roots: Roots, out: Path | None) -> Path:
    """``<RUNTIME>/observatory``, or an explicit directory that lies in no source and not in the checkout."""
    own = roots.runtime / DIRECTORY
    if out is None:
        return own
    out = Path(os.path.abspath(out))
    if storage_roots.is_inside(out, own):
        return out
    for name, root in (("RUNTIME", roots.runtime), ("SPOOL", roots.spool), ("BACKUP", roots.backup), ("the CSD backup", roots.csd_backup),
                       ("the checkout", roots.config), ("the checkout", storage_roots.CHECKOUT)):
        if root is not None and storage_roots.is_inside(out, root):
            raise ExportRefused(f"--out lies inside {name}: the export writes only below <RUNTIME>/{DIRECTORY} or outside every source")
    return out


# --- small helpers -------------------------------------------------------------------------------------------------------


def _iso(moment: datetime) -> str:
    return moment.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def _instant(text: Any) -> datetime | None:
    try:
        value = datetime.fromisoformat(str(text).replace("Z", "+00:00"))
    except ValueError:
        return None
    return value if value.tzinfo else value.replace(tzinfo=timezone.utc)


def _written_at(path: Path) -> str:
    return _iso(datetime.fromtimestamp(path.stat().st_mtime, timezone.utc))


def _read_bytes(path: Path) -> bytes:
    """A file that its producer may be replacing at this moment (Windows refuses the open): tried again for a moment."""
    for wait in (0.05, 0.2, 0.5):
        try:
            return path.read_bytes()
        except PermissionError:
            time.sleep(wait)
    return path.read_bytes()


def _read_json(path: Path) -> dict[str, Any]:
    doc = json.loads(_read_bytes(path))
    if not isinstance(doc, dict):
        raise ValueError(f"{path.name} is not a JSON object")
    return doc


def _own_json(path: Path, schema: str) -> dict[str, Any] | None:
    """A file this export wrote earlier, or ``None`` when it is missing, unreadable or of another schema (then it is made again)."""
    try:
        doc = _read_json(path)
    except (OSError, ValueError):
        return None
    return doc if doc.get("schema") == schema else None


def _tail_rows(path: Path) -> list[dict[str, Any]]:
    """The JSON lines in the last :data:`TAIL_BYTES` of a log, oldest first; a torn line is left out. The file is never read whole."""
    with open(path, "rb") as handle:
        size = handle.seek(0, os.SEEK_END)
        handle.seek(max(0, size - TAIL_BYTES))
        lines = handle.read().split(b"\n")
    rows = []
    for line in lines[1:] if size > TAIL_BYTES else lines:
        try:
            row = json.loads(line)
        except ValueError:
            continue
        if isinstance(row, dict):
            rows.append(row)
    return rows


def _cause(error: BaseException) -> str:
    text = (error.strerror or "") if isinstance(error, OSError) else str(error)
    return f"{type(error).__name__}: {text}"[:400]


def _pick(doc: Mapping[str, Any] | None, *names: str) -> dict[str, Any]:
    return {name: (doc or {}).get(name) for name in names}


def _attainment(words: int, target: int) -> float:
    return round(words / target, 4)


# --- registry ------------------------------------------------------------------------------------------------------------


def _registry_outlets(roots: Roots) -> Mapping[str, Mapping[str, Any]]:
    from . import registry

    return registry.load_registry(roots.config / "config" / "outlet_registry.json").outlets


def _name(outlet: Mapping[str, Any]) -> str:
    names = outlet["display_names"]
    return next((n["name"] for n in reversed(names) if n.get("valid_to") in (None, "unknown")), names[-1]["name"])


def registry_block(roots: Roots, outlets: Mapping[str, Mapping[str, Any]]) -> dict[str, Any]:
    return {
        "source": "config/outlet_registry.json", "source_root": "REPOSITORY",
        "as_of": None, "as_of_reason": "the registry file states no date of its own",
        "countries": sorted({o["country_id"] for o in outlets.values()}),
        "outlets": [{"outlet_id": oid, "name": _name(o), **_pick(o, "country_id", "registration_status", "outlet_type", "region", "scope",
                                                                 "editorial_profile")} for oid, o in sorted(outlets.items())]}


# --- stock ---------------------------------------------------------------------------------------------------------------


def _snapshot_summary(name: str, doc: Mapping[str, Any]) -> dict[str, Any]:
    countries: dict[str, dict[str, int]] = {}
    for row in doc["rows"]:
        entry = countries.setdefault(row["country_id"], {"body_words": 0, "documents": 0})
        entry["body_words"] += row["body_words"]
        entry["documents"] += row["documents"]
    return {"file": name, "date": f"{name[:4]}-{name[4:6]}-{name[6:8]}", "quarter": doc["quarter"], "target": doc["target_body_words_per_country"],
            "body_words": sum(c["body_words"] for c in countries.values()), "documents": sum(c["documents"] for c in countries.values()),
            "countries": countries}


def stock_series(roots: Roots, out: Path) -> dict[str, Any]:
    """The last snapshot of each day and quarter. A snapshot is write-once, so each is read once ever: the cache keeps how far the history
    was read. A snapshot that cannot be read is named in ``skipped``."""
    directory = roots.runtime.joinpath("scientific", "stock", "history")
    cache = _own_json(out / SERIES_FILE, SERIES_SCHEMA) or {"schema": SERIES_SCHEMA, "read_through": "", "days": {}, "skipped": []}
    new = [n for n in sorted(os.listdir(directory)) if re.fullmatch(r"\d{8}T\d{6}Z\.json", n) and n > cache["read_through"]]
    for name in new:
        try:
            summary = _snapshot_summary(name, _read_json(directory / name))
            cache["days"][f"{summary['date']}|{summary['quarter']}"] = summary
        except (OSError, ValueError, KeyError, TypeError):
            cache["skipped"].append(name)
        cache["read_through"] = name
    if new:
        write_bytes_atomic(out / SERIES_FILE, record_json(cache))
    return cache


def closing_stocks(roots: Roots) -> dict[str, dict[str, Any]]:
    """The newest closing snapshot of every past quarter that has one (CPD-0085), with its open documents."""
    found: dict[str, dict[str, Any]] = {}
    directory = roots.runtime.joinpath("scientific", "stock", "closing")
    for quarter in sorted(os.listdir(directory)) if directory.is_dir() else ():
        names = sorted(n for n in os.listdir(directory / quarter) if re.fullmatch(r"\d{8}T\d{6}Z\.json", n))
        if names:
            doc = _read_json(directory / quarter / names[-1])
            found[quarter] = {**_snapshot_summary(names[-1], doc), "pending": doc["pending"]["documents"]}
    return found


def newest_stock(roots: Roots) -> tuple[str, dict[str, Any]]:
    directory = roots.runtime.joinpath("scientific", "stock", "history")
    names = sorted(n for n in os.listdir(directory) if re.fullmatch(r"\d{8}T\d{6}Z\.json", n))
    if not names:
        raise FileNotFoundError(2, "no stock snapshot exists")
    return names[-1], _read_json(directory / names[-1])


def stock_block(name: str, doc: Mapping[str, Any], countries: Iterable[str], series: Mapping[str, Any], now: datetime) -> dict[str, Any]:
    target = doc["target_body_words_per_country"]
    stated = {c["country_id"]: c for c in doc["countries"]}
    outlets: dict[str, dict[str, int]] = {}
    documents: dict[str, int] = {}
    for row in doc["rows"]:
        per = outlets.setdefault(row["country_id"], {})
        per[row["outlet_id"]] = per.get(row["outlet_id"], 0) + row["body_words"]
        documents[row["country_id"]] = documents.get(row["country_id"], 0) + row["documents"]
    table = []
    for country in sorted(set(countries) | set(stated) | set(outlets)):
        per = outlets.get(country, {})
        words = sum(per.values())
        if (words, documents.get(country, 0)) != (stated.get(country, {}).get("body_words", 0), stated.get(country, {}).get("documents", 0)):
            raise ValueError(f"{name}: the rows of {country} do not give its country total")
        largest = min(per, key=lambda o: (-per[o], o)) if words else None
        entry = {"country_id": country, "body_words": words, "documents": documents.get(country, 0), "outlets": len(per),
                 "attainment": _attainment(words, target), "missing_words": max(0, target - words), "largest_outlet_id": largest,
                 "largest_outlet_share": round(per[largest] / words, 4) if largest else None}
        if largest is None:
            entry["largest_outlet_reason"] = "the country has no body words in this snapshot"
        table.append(entry)
    words = sum(c["body_words"] for c in table)
    valid = _instant(doc["valid_until"])
    return {
        "source": f"scientific/stock/history/{name}", "source_root": "RUNTIME", "as_of": doc["data_as_of"],
        **_pick(doc, "generated_at", "valid_until"), "fresh": valid is not None and now <= valid,
        **_pick(doc, "quarter", "target_body_words_per_country", "counting_rule"),
        "totals": {"body_words": words, "documents": sum(c["documents"] for c in table),
                   "countries_with_material": sum(1 for c in table if c["documents"]), "outlets_with_material": sum(c["outlets"] for c in table),
                   "target_total": target * len(table), "attainment": _attainment(words, target * len(table)),
                   "countries_at_target": sum(1 for c in table if c["body_words"] >= target),
                   "missing_words": sum(c["missing_words"] for c in table)},      # per country: a surplus elsewhere fills no gap
        "countries": table,
        "rows": [_pick(r, "country_id", "outlet_id", "month", "body_words", "documents") for r in doc["rows"]],
        **_pick(doc, "text_reuse", "beside_the_stock", "completeness", "pending"),
        "series": [{**_pick(day, "date", "body_words", "documents"), "countries": {c: v["body_words"] for c, v in sorted(day["countries"].items())}}
                   for _, day in sorted(series["days"].items()) if day["quarter"] == doc["quarter"]],
        "series_skipped": series["skipped"]}


def quarters_block(newest_quarter: str, series: Mapping[str, Any], closing: Mapping[str, Any] | None = None) -> list[dict[str, Any]]:
    """One entry per quarter with a snapshot, from its last one. ``final``: a later quarter has a snapshot, so the producer, which counts
    only the current quarter, writes this one no more. A closing snapshot (CPD-0085) replaces the last one of its quarter, which is
    ``final`` only once nothing of it is open."""
    last: dict[str, dict[str, Any]] = {}
    for _, day in sorted(series["days"].items()):
        if day["quarter"] not in last or day["file"] > last[day["quarter"]]["file"]:
            last[day["quarter"]] = day
    last.update({q: s for q, s in (closing or {}).items() if q < newest_quarter})
    return [{"quarter": q, "snapshot": day["file"], "final": q < newest_quarter and not day.get("pending"),
             "countries": [{"country_id": c, **v, "attainment": _attainment(v["body_words"], day["target"])} for c, v in sorted(day["countries"].items())]}
            for q, day in sorted(last.items())]


# --- intakes, acquisition, raw copies ------------------------------------------------------------------------------------


def _holds(register: Mapping[str, Any] | None) -> list[dict[str, str]]:
    """An intake's holds without addresses: an outlet id, or the host of the held origin or address."""
    out = []
    for subject, reason in sorted((register or {}).items()):
        if "://" in subject:
            parts = urlsplit(subject)
            out.append({"kind": "origin" if parts.path in ("", "/") else "address", "subject": parts.netloc, "reason": str(reason)})
        else:
            out.append({"kind": "outlet", "subject": subject, "reason": str(reason)})
    return out


def _unit_sums(roots: Roots, intake_id: str, earlier: Mapping[str, Any] | None) -> dict[str, Any]:
    """What the unit files of an intake deliver. Unit files are write-once: with the same names as in the previous export its sums still hold
    and no file is opened. A local unit counts only while its run has no regular unit (that one supersedes it)."""
    from . import exchange

    regular, local = exchange.unit_files(roots.runtime, intake_id), exchange.local_unit_files(roots.runtime, intake_id)
    done = {path.name for path in regular}
    local = [path for path in local if path.name not in done]
    if not regular and not local:
        why = "the intake has no unit files (before exchange/v1, or no run closed yet)"
        return {"units": None, "units_reason": why, "units_digest": None, "raw_preserved": None, "local_verified": None, "units_closed_at": None, "raw_preserved_reason": why,
                "local_verified_reason": why}
    digest = sha256_bytes("\n".join([p.name for p in regular] + ["local/" + p.name for p in local]).encode())[:16]
    keys = ("units_digest", "raw_preserved", "local_verified", "units_closed_at")
    if earlier and earlier.get("units_digest") == digest and earlier.get("raw_preserved") is not None:
        return {"units": len(regular), **_pick(earlier, *keys)}
    try:
        units, held = [exchange.read_unit(p) for p in regular], [exchange.read_local_unit(p) for p in local]
    except exchange.ExchangeError as error:
        why = roots.scrub(_cause(error))
        return {"units": len(regular), "units_digest": digest, "raw_preserved": None, "local_verified": None, "units_closed_at": None,
                "raw_preserved_reason": why, "local_verified_reason": why}
    return {"units": len(regular), "units_digest": digest, "raw_preserved": sum(u["counts"]["raw_preserved"] for u in [*units, *held]),
            "local_verified": sum(u["counts"]["local_verified"] for u in held), "units_closed_at": max(u["closed_at"] for u in [*units, *held])}


def _budget(roots: Roots, state: Mapping[str, Any]) -> dict[str, Any]:
    plan = (state.get("baseline") or {}).get("plan")
    try:
        return {"request_budget": _read_json(roots.config / plan)["budget"]["total_requests"]}
    except (OSError, ValueError, KeyError, TypeError) as error:
        return {"request_budget": None, "request_budget_reason": f"the plan is not readable in this checkout ({type(error).__name__})"}


def _ended(state: Mapping[str, Any], receipt: Mapping[str, Any]) -> dict[str, Any]:
    """When an intake stopped asking. No producer records that instant, so the field names what it rests on."""
    finalized, deadline = (state.get("finalized") or {}).get("at"), state.get("deadline_at_utc")
    if state.get("stopped_because") or receipt.get("stopped_because"):
        at = state.get("last_checkpoint_at")
        basis = "the last checkpoint of a stopped intake (a lower bound; the stop itself is not recorded)"
    else:
        at = min((t for t in (finalized, deadline) if t), default=None, key=lambda t: _instant(t) or datetime.max.replace(tzinfo=timezone.utc))
        basis = "the binding deadline" if at == deadline else "the finalization, which came before the deadline"
    started = _instant(state.get("started_at_utc"))
    if at is None or started is None:
        return {"ended_at": None, "ended_at_reason": "the state records no end", "hours": None}
    return {"ended_at": at, "ended_at_basis": basis, "hours": round((_instant(at) - started).total_seconds() / 3600, 2)}


def _finished_intake(roots: Roots, state: Mapping[str, Any], receipt: Mapping[str, Any], sums: Mapping[str, Any]) -> dict[str, Any]:
    requests, verification = receipt.get("requests") or {}, receipt.get("verification") or {}
    entry = {
        **_pick(state, "intake_id", "controller", "status"), "outcome": (state["finalized"] or {}).get("outcome"),
        "started_at": state.get("started_at_utc"), **_ended(state, receipt), "finalized_at": state["finalized"].get("at"),
        "requests": requests.get("total", state.get("requests_total")), **_budget(roots, state), "item_requests": requests.get("item"),
        "item_pages_2xx": receipt.get("item_pages_2xx"), "runs": receipt.get("runs"), "outlets": receipt.get("outlets_with_item_pages"),
        "holds_that_arose": _holds(receipt.get("holds_that_arose")), "verification": verification.get("status"),
        "verification_failed_checks": [c.get("check") for c in verification.get("checks") or [] if c.get("status") != "PASS"], **sums}
    if not receipt:
        entry["reason"] = "no receipt: item requests, item pages, runs, outlets and verification are unknown"
    return entry


def _open_intake(roots: Roots, state: Mapping[str, Any], sums: Mapping[str, Any]) -> dict[str, Any]:
    adaptive = state.get("adaptive")
    entry = {
        **_pick(state, "intake_id", "controller", "status", "cycle"), "started_at": state.get("started_at_utc"), "deadline_at": state.get("deadline_at_utc"),
        "requests": state.get("requests_total"), **_budget(roots, state), "errors": len(state.get("errors") or []), "holds": _holds(state.get("holds")),
        "units_published": sums["units"] or 0, "units_waiting": len(adaptive.get("unpublished") or {}) if isinstance(adaptive, dict) else None,
        "finalization_waits": None if state.get("preservation") == "nothing pending" else state.get("finalization_waits"), **{k: v for k, v in sums.items() if k not in ("units", "units_reason")}}
    if entry["units_waiting"] is None:
        entry["units_waiting_reason"] = "this controller publishes no units"
        if sums["units"] is None:
            entry.update(units_published=None, units_published_reason=sums["units_reason"])
    return entry


def intakes_block(roots: Roots, previous: Mapping[str, Any] | None) -> dict[str, Any]:
    before = (previous or {}).get("intakes") or {}
    known = {e["intake_id"]: e for e in [*(before.get("history") or []), *(before.get("other_unfinished") or []), before.get("current")] if e}
    finished, unfinished, unreadable, written = [], [], [], []
    for path in sorted((roots.runtime / "intake").glob("*/state.json")):
        try:
            state = _read_json(path)
            sums = _unit_sums(roots, state["intake_id"], known.get(state["intake_id"]))
            if state.get("finalized") is None:
                unfinished.append(_open_intake(roots, state, sums))
                written.append(_written_at(path))
            else:
                receipt = path.with_name("receipt.json")
                finished.append(_finished_intake(roots, state, _read_json(receipt) if receipt.is_file() else {}, sums))
                written.append(state["finalized"].get("at") or _written_at(path))
        except (OSError, ValueError, KeyError, TypeError) as error:
            unreadable.append({"intake_id": path.parent.name, "reason": roots.scrub(_cause(error))})
    unfinished.sort(key=lambda e: (e["status"] == "RUNNING", e["started_at"] or ""), reverse=True)
    return {"source": "intake/*/{state,receipt}.json, intake/*/units", "source_root": "RUNTIME", "as_of": max(written, default=None),
            "current": unfinished[0] if unfinished else None, "other_unfinished": unfinished[1:],
            "history": sorted(finished, key=lambda e: e["started_at"] or ""), "unreadable": unreadable}


def _unfinished(intakes: Mapping[str, Any]) -> list[Mapping[str, Any]]:
    if not intakes.get("available"):
        raise LookupError("the intakes cannot be read: " + str(intakes.get("reason")))
    if intakes["unreadable"]:
        raise LookupError(f"{len(intakes['unreadable'])} intake state(s) cannot be read: whether an intake is open is unknown")
    return [e for e in [intakes["current"], *intakes["other_unfinished"]] if e]


def acquisition_block(roots: Roots, intakes: Mapping[str, Any]) -> dict[str, Any]:
    policy = _read_json(roots.config / "config" / "acquisition_policy.json")
    if policy.get("external_acquisition") not in ("enabled", "disabled"):
        raise ValueError("the policy states no external_acquisition")
    states = [e["status"] for e in _unfinished(intakes)]
    return {"source": "config/acquisition_policy.json", "source_root": "REPOSITORY", "as_of": intakes["as_of"],
            "external_acquisition": policy["external_acquisition"], "policy_version": policy.get("policy_version"),
            "state": "INTAKE_RUNNING" if "RUNNING" in states else "FINALIZING" if states else "IDLE"}


def raw_copies_block(intakes: Mapping[str, Any]) -> dict[str, Any]:
    _unfinished(intakes)
    entries = [*intakes["history"], *intakes["other_unfinished"], *([intakes["current"]] if intakes["current"] else [])]
    counted = [e for e in entries if e["units_digest"]]
    out = {"source": "intake/*/units, intake/*/units_local", "source_root": "RUNTIME",
           "as_of": max((e["units_closed_at"] for e in counted if e["units_closed_at"]), default=None),
           "scope": "answered article pages (2xx items) of the intakes that publish units; feeds, sitemaps and robots files are not counted",
           "intakes": sorted(e["intake_id"] for e in counted), "intakes_without_units": sorted(e["intake_id"] for e in entries if not e["units_digest"])}
    missing = [e["intake_id"] for e in counted if e["raw_preserved"] is None]
    if missing or not counted:
        why = f"unit files cannot be read: {', '.join(missing)}" if missing else "no intake has unit files"
        return {**out, "raw_preserved_items": None, "local_verified_items": None, "reason": why}
    return {**out, "raw_preserved_items": sum(e["raw_preserved"] for e in counted), "local_verified_items": sum(e["local_verified"] for e in counted)}


# --- processing and worker -----------------------------------------------------------------------------------------------


def processing_block(roots: Roots, stock_doc: Mapping[str, Any] | None) -> dict[str, Any]:
    ticks = _tail_rows(roots.runtime / "scientific" / "ticks.jsonl")
    if not ticks:
        raise ValueError("ticks.jsonl holds no readable tick")
    tick = ticks[-1]
    attention = _read_json(roots.runtime / "scientific" / "attention.json")
    units = tick.get("units") or {}
    beside, complete = (stock_doc or {}).get("beside_the_stock") or {}, (stock_doc or {}).get("completeness") or {}
    out = {"source": "scientific/ticks.jsonl, scientific/attention.json, the newest stock snapshot", "source_root": "RUNTIME", "as_of": tick.get("at"),
           "states": beside.get("states"), "core_decisions": beside.get("core_decisions"), "backlog": complete.get("backlog"),
           "counts_as_of": (stock_doc or {}).get("generated_at"), "units_admitted": units.get("admitted"),
           "units_refused": len(units["refused"]) if isinstance(units.get("refused"), list) else None, "escalated": attention.get("escalated"),
           "needs_a_person": attention.get("needs_a_person"),
           "last_tick": _pick(tick, "at", "state", "scope_version", "processed", "backlog_before", "seconds")}
    if stock_doc is None:
        out["reason"] = "no stock snapshot can be read: states, CORE decisions and backlog are unknown"
    return out


def _lock_held(directory: Path) -> bool:
    """Whether a process holds the lock of ``directory`` (the question of the worker's supervisor script): a try-lock released at once. No lock
    file, no holder; none is created."""
    from .exclusive import LOCK_NAME, _lock

    try:
        descriptor = os.open(directory / LOCK_NAME, os.O_RDWR | getattr(os, "O_BINARY", 0))
    except FileNotFoundError:
        return False
    try:
        _lock(descriptor)
    except OSError:
        return True
    finally:
        os.close(descriptor)
    return False


def worker_block(roots: Roots, intakes: Mapping[str, Any], now: datetime) -> dict[str, Any]:
    from . import core_pipeline
    from . import preservation_worker as W

    workspace = core_pipeline.Workspace(roots.runtime)
    directory = W.worker_directory(workspace)
    if not (directory / ".writer.lock").is_file():           # W.summary would create the directory and the lock file
        raise FileNotFoundError(2, "no preservation worker has run in this workspace")
    summary = W.summary(workspace)
    out = {"source": "work/preservation_worker", "source_root": "RUNTIME", "as_of": _iso(now), "alive": summary["alive"],
           "supervisor_alive": _lock_held(directory / "supervisor"), "expected": None, "inbox": summary["inbox"],
           "receipts_waiting": summary["receipts_waiting"], "refused": summary["refused"], "heartbeat_at": summary["heartbeat_at"]}
    try:
        out["expected"] = bool(_unfinished(intakes)) or summary["inbox"] > 0
    except LookupError as error:
        out["expected_reason"] = str(error)
    return out


# --- the CSD -------------------------------------------------------------------------------------------------------------


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(_read_bytes(path)).hexdigest()


def layers_key(release_directory: Path) -> str:
    """What the rows of a state are made of: the digest of its sorted (table, layer, segment, layer version) bindings."""
    import pyarrow.parquet as pq

    rows = pq.read_table(release_directory / "SEGMENTS.parquet", columns=["table", "layer", "segment", "layer_version"]).to_pylist()
    bound = sorted({(r["table"], r["layer"], r["segment"], r["layer_version"] or "") for r in rows})
    return sha256_bytes(json.dumps(bound, ensure_ascii=False, separators=(",", ":")).encode("utf-8"))


_OBS = """CREATE TEMP TABLE obs AS SELECT document_id, country_id, outlet_id, publication_month AS month, substr(fetch_started_at, 1, 7) AS fetched,
 core_decision AS decision, core_ruleset AS ruleset, """ + ", ".join(
    f"TRY_CAST(json_extract_string(nlp_parser_words_by_text_type, '$.{kind}') AS BIGINT) AS {kind}" for kind in ("body", "title", "subtitle", "subheading", "caption")) + " FROM documents"
_ACCEPTED = "(SELECT * FROM obs WHERE decision = 'ACCEPT')"
_COLS = ("country_id", "outlet_id", "quarter", "month", "documents", "body_words", "title_words", "subtitle_words", "subheading_words", "caption_words")

# ``duplicate_of``: reuse within one outlet; ``syndicated_copy_of``: between outlets (text_reuse.py). Neither is a technical duplicate.
_REUSE_FIELDS = ("same_outlet_documents", "same_outlet_body_words", "syndicated_documents", "syndicated_body_words")
_REUSE_SUMS = ", ".join(f"count(*) FILTER (relation = '{r}'), coalesce(sum(o.body) FILTER (relation = '{r}'), 0)::BIGINT"
                        for r in ("duplicate_of", "syndicated_copy_of"))


def _quarter(month: str | None) -> str | None:
    return f"{month[:4]}-Q{(int(month[5:7]) + 2) // 3}" if month else None


def _reuse(con, manifest: Mapping[str, Any]) -> dict[str, Any]:
    layer = (manifest.get("layers") or {}).get("reuse")
    if layer is None or not con.execute("SELECT count(*) FROM information_schema.tables WHERE table_name = 'relations'").fetchone()[0]:
        return {"available": False, "reason": "this state binds no text-reuse layer"}
    # a copy with several relations is one document: distinct subjects before any word is added
    by_class = con.execute(f"""WITH r AS (SELECT relation, text_match, document_id, count(*) AS n FROM relations GROUP BY ALL)
        SELECT r.relation, r.text_match, sum(r.n)::BIGINT, count(*), coalesce(sum(o.body), 0)::BIGINT
        FROM r JOIN {_ACCEPTED} o USING (document_id) GROUP BY ALL ORDER BY ALL""").fetchall()
    by_country = con.execute(f"""WITH r AS (SELECT DISTINCT relation, document_id FROM relations)
        SELECT o.country_id, {_REUSE_SUMS} FROM r JOIN {_ACCEPTED} o USING (document_id) GROUP BY ALL ORDER BY ALL""").fetchall()
    totals = con.execute(f"""WITH r AS (SELECT DISTINCT relation, document_id FROM relations)
        SELECT {_REUSE_SUMS}, (SELECT count(*) FROM {_ACCEPTED} WHERE document_id IN (SELECT document_id FROM r)),
               (SELECT coalesce(sum(body), 0)::BIGINT FROM {_ACCEPTED} WHERE document_id IN (SELECT document_id FROM r))
        FROM r JOIN {_ACCEPTED} o USING (document_id)""").fetchone()
    return {"available": True, "instrument": ", ".join(layer.get("versions") or []), "admission_status": layer.get("admission_status") or layer.get("status"),
            "limitation": REUSE_LIMITATION,
            "by_class": [dict(zip(("relation", "text_match", "relations", "documents", "body_words"), r)) for r in by_class],
            "by_country": [dict(zip(("country_id", *_REUSE_FIELDS), r)) for r in by_country],
            "totals": dict(zip((*_REUSE_FIELDS, "any_reuse_documents", "any_reuse_body_words"), totals))}


_WORDS_COLS = ("country_id", "outlet_id", "quarter", "month", "words")


def _words_by_form(con, manifest: Mapping[str, Any], accepted: list[tuple]) -> dict[str, Any]:
    """The column ``words_by_form`` of the state over the accepted documents, per row of ``rows``. Without the column, or with a document
    that has no value, there is no figure: ``null`` with its reason, never 0, never another count and never a part of the sum."""
    out = {"rule": WORDS_BY_FORM_RULE, "words": None, "available": False, "cols": list(_WORDS_COLS), "rows": None}
    if not con.execute("SELECT count(*) FROM information_schema.columns WHERE table_name = 'documents' AND column_name = 'words_by_form'").fetchone()[0]:
        return {**out, "reason": "this state carries no column words_by_form"}
    versions = ((manifest.get("layers") or {}).get("words_by_form") or {}).get("versions")
    if versions != [WORDS_BY_FORM_RULE]:
        return {**out, "reason": f"the column is of another rule: {versions}"}
    found = con.execute("""SELECT o.country_id, o.outlet_id, o.month, coalesce(sum(d.words_by_form), 0)::BIGINT,
        count(*) FILTER (d.words_by_form IS NULL) FROM obs o JOIN documents d USING (document_id) WHERE o.decision = 'ACCEPT'
        GROUP BY ALL ORDER BY ALL""").fetchall()
    lacking = sum(r[4] for r in found)
    if lacking:
        return {**out, "reason": f"{lacking} accepted document(s) have no value"}
    words = {(c, o, m): n for c, o, m, n, _lacking in found}
    rows = [[c, o, _quarter(m), m, words[(c, o, m)]] for c, o, m in accepted]
    return {**out, "available": True, "words": sum(words.values()), "rows": rows}


def compose(store: Path, perspective: Mapping[str, Any], manifest: Mapping[str, Any]) -> dict[str, Any]:
    """The aggregate of one state, read through the dataset's own reader: it refuses a state whose manifest, binding files or seal do not
    hold. In memory; nothing is spilled to disk."""
    import duckdb

    from .csd import views

    started = time.perf_counter()
    release = perspective["kind"] == "release"
    con = duckdb.connect()
    try:
        con.execute("SET temp_directory = ''")
        views.connect(store, perspective["state_id"], con=con, threads=2, memory_limit="1GB", allow_working_state=not release,
                      max_seal_age_days=RELEASE_SEAL_MAX_AGE_DAYS if release else None)
        con.execute(_OBS)
        rows = con.execute(f"""SELECT country_id, outlet_id, month, count(*), coalesce(sum(body), 0)::BIGINT, coalesce(sum(title), 0)::BIGINT,
            coalesce(sum(subtitle), 0)::BIGINT, coalesce(sum(subheading), 0)::BIGINT, coalesce(sum(caption), 0)::BIGINT
            FROM {_ACCEPTED} GROUP BY ALL ORDER BY ALL""").fetchall()
        documents, words, no_month, no_outlet, no_body = con.execute(f"""SELECT count(*), coalesce(sum(body), 0)::BIGINT, count(*) FILTER (month IS NULL),
            count(*) FILTER (outlet_id IS NULL), count(*) FILTER (body IS NULL) FROM {_ACCEPTED}""").fetchone()
        every, distinct = con.execute("SELECT count(*), count(DISTINCT document_id) FROM obs").fetchone()
        acquired = con.execute(f"SELECT month, fetched, count(*), coalesce(sum(body), 0)::BIGINT FROM {_ACCEPTED} GROUP BY ALL ORDER BY ALL").fetchall()
        core = con.execute("SELECT decision, ruleset, count(*) FROM obs GROUP BY ALL ORDER BY ALL").fetchall()
        reuse = _reuse(con, manifest)
        by_form = _words_by_form(con, manifest, [tuple(r[:3]) for r in rows])
    finally:
        con.close()
    sums = sum(r[3] for r in rows), sum(r[4] for r in rows)
    checks = [("row_documents_equal_total", sums[0] == documents, f"{sums[0]} in the rows, {documents} counted at once"),
              ("row_body_words_equal_total", sums[1] == words, f"{sums[1]} in the rows, {words} counted at once"),
              ("documents_equal_manifest", every == distinct == manifest["documents"],
               f"{every} rows, {distinct} document ids, {manifest['documents']} in the manifest"),
              ("core_decisions_sum_to_documents", sum(c[2] for c in core) == every, f"{sum(c[2] for c in core)} of {every}")]
    return {"schema": COMPOSITION_SCHEMA, "composer": COMPOSER, "perspective": dict(perspective),
            "population": "CORE/BODY: documents with an accepted CORE decision, words of the text type body (parser words)",
            "documents": documents, "body_words": words, "cols": list(_COLS),
            "rows": [[c, o, _quarter(m), m, *numbers] for c, o, m, *numbers in rows],
            "acquired": [dict(zip(("month_published", "month_fetched", "documents", "body_words"), r)) for r in acquired],
            "core": [dict(zip(("decision", "ruleset", "documents"), r)) for r in core], "reuse": reuse, "words_by_form": by_form,
            "unknown": {"publication_month": no_month, "outlet": no_outlet, "body_words": no_body},
            "checks": [{"name": n, "ok": bool(ok), "detail": d} for n, ok, d in checks], "seconds": round(time.perf_counter() - started, 3)}


def composition_file(roots: Roots, out: Path, state_id: str, manifest: Mapping[str, Any], manifest_sha256: str, key: str) -> dict[str, Any]:
    """The composition of one state: reused when its members, its layers and the way of counting are the ones of the file that stands."""
    name = f"{COMPOSITION_DIRECTORY}/{key}.json"
    release = manifest["freeze_kind"] == "release"
    try:
        layers = layers_key(roots.runtime.joinpath("csd", "store", "releases", state_id))
        have = _own_json(out / name, COMPOSITION_SCHEMA)
        if have and have.get("composer") == COMPOSER and all(c["ok"] for c in have["checks"]) and \
                (have["perspective"]["membership_sha256"], have["perspective"]["layers_key"]) == (manifest["membership_sha256"], layers):
            return {"composition_file": name, "composition_reused": True}
        perspective = {"key": key, "kind": "release" if release else "working_state", "state_id": state_id, "manifest_sha256": manifest_sha256,
                       "membership_sha256": manifest["membership_sha256"], "layers_key": layers, "frozen_at" if release else "at": manifest["frozen_utc"]}
        write_bytes_atomic(out / name, record_json(compose(roots.runtime / "csd" / "store", perspective, manifest)))
        return {"composition_file": name, "composition_reused": False}
    except Exception as error:  # noqa: BLE001 -- a missing library, a refused state: this figure is missing, the block is not
        return {"composition_file": None, "composition_reason": roots.scrub(_cause(error))}


def _manifest(roots: Roots, state_id: str) -> tuple[dict[str, Any], str]:
    raw = _read_bytes(roots.runtime.joinpath("csd", "store", "releases", state_id, "CSD_RELEASE.json"))
    return json.loads(raw), sha256_bytes(raw)


def _seal(roots: Roots, state_id: str, manifest_sha256: str) -> dict[str, Any]:
    try:
        seal = _read_json(roots.runtime.joinpath("csd", "store", "seals", f"{state_id}.json"))
    except OSError:
        return {"verified": None, "verified_reason": "no verification seal on the runtime copy"}
    if seal.get("manifest_sha256") != manifest_sha256:
        return {"verified": None, "verified_reason": "the seal names another manifest"}
    return {"verified": {"outcome": seal.get("outcome"), "at": seal.get("verified_utc"), "scope": f"the runtime copy ({seal.get('verifier')})"}}


def _protection(roots: Roots, state_id: str) -> dict[str, Any]:
    """The two protection copies of a release, from the local records alone: the share is not asked."""
    if roots.csd_backup is None:
        unknown = {"state": "UNKNOWN", "verified_at": None, "reason": roots.reasons.get("CSD_BACKUP")}
        return {"backup": unknown, "preservation": dict(unknown)}
    from .csd import backup, preserve

    holding = {}
    for date in backup.verified_names(roots.csd_backup):
        record = backup.read_record(roots.csd_backup / date) or {}
        if ((record.get("verified") or {}).get(state_id) or {}).get("ok") is True:
            holding[date] = record
    if not holding:
        absent = {"state": "NOT_VERIFIED", "verified_at": None, "reason": "no verified backup copy names this release"}
        return {"backup": absent, "preservation": {**absent, "reason": "only a verified backup copy is transferred, and none names this release"}}
    newest = max(holding)                                  # the lasting copy sorts after every date
    out = {"backup": {"state": "VERIFIED", "verified_at": holding[newest].get("at"), "copy": newest}}
    last = preserve.read_state(roots.csd_backup).get("last_preserved") or {}
    if state_id in (last.get("releases") or []) and last.get("file_fixity") == "PASS":   # policy /2 names what it holds
        out["preservation"] = {"state": "VERIFIED", "verified_at": last.get("at"), "copy": last.get("date"),
                               "basis": "the local record of the transfer (preserve_state.json); the share was not contacted"}
    elif last.get("date") in holding and last["date"] != backup.LASTING and last.get("backup_copy_id") == holding[last["date"]].get("copy_id"):
        out["preservation"] = {"state": "VERIFIED", "verified_at": last.get("at"), "copy": last["date"],
                               "basis": "the local record of the transfer (preserve_state.json); the share was not contacted"}
    else:
        out["preservation"] = {"state": "UNKNOWN", "verified_at": None, "reason": "the local record names no preserved copy that holds this release"}
    return out


def _release(roots: Roots, out: Path, state_id: str) -> dict[str, Any]:
    manifest, digest = _manifest(roots, state_id)
    statistics, previous = manifest.get("statistics") or {}, manifest.get("previous_release")
    entry = {"release_id": state_id, "frozen_at": manifest["frozen_utc"], "manifest_sha256": digest, **_pick(manifest, "membership_sha256", "documents"),
             **_pick(statistics, "parts", "rows"), "predecessor": None, "decision": manifest.get("decision"),
             "contract": f"{manifest['format']} (revision {manifest['contract_revision']})",
             **composition_file(roots, out, state_id, manifest, digest, state_id), **_seal(roots, state_id, digest),
             "layers": [{"layer": name, "table": layer.get("table"), "version": ", ".join(layer.get("versions") or []),
                         "admission_status": layer.get("admission_status") or layer.get("status")} for name, layer in sorted((manifest.get("layers") or {}).items())],
             **_protection(roots, state_id)}
    try:
        is_release = bool(previous) and _manifest(roots, previous)[0]["freeze_kind"] == "release"
    except (OSError, ValueError, KeyError):
        is_release = False
        entry["predecessor_reason"] = f"it names {previous}, whose manifest cannot be read"
    if is_release:
        entry["predecessor"] = previous
    else:
        entry.setdefault("predecessor_reason", f"no earlier release; frozen from the working state {previous}" if previous else "no earlier release")
    return entry


def _csd_backups(roots: Roots, now: datetime) -> dict[str, Any]:
    if roots.csd_backup is None:
        return {"backup": None, "backup_reason": roots.reasons.get("CSD_BACKUP"), "fixity": None, "fixity_reason": roots.reasons.get("CSD_BACKUP")}
    from .csd import backup, protection

    seen, newest = backup.classify(roots.csd_backup), backup.newest_verified(roots.csd_backup)
    verified_at = newest[1].get("at") if newest else None
    log = roots.csd_backup / backup.LOG
    attempts = [(r.get("at") or "", r.get("outcome"), "the backup log") for r in (_tail_rows(log) if log.is_file() else []) if r.get("event") == "backup"]
    cut = None                                              # a run of the lasting copy that was cut off: started, no result
    for row in (_tail_rows(log) if log.is_file() else []):
        cut = row if row.get("event") == "backup_started" and row.get("kind") == "lasting" else None if row.get("event") == "backup" else cut
    if cut:
        attempts.append((cut.get("at") or "", "UNFINISHED", "the backup log: the run started and wrote no result"))
    for name in seen["unverified"]:                         # a dated copy that was cut off wrote no log line
        marker = backup.read_started(roots.csd_backup / name) or {}
        ended = (marker.get("ended") or {}).get("outcome")
        attempts.append((marker.get("at") or _written_at(roots.csd_backup / name), ended or "UNFINISHED",
                         "the copy's own start marker" if marker else "the unfinished directory's own time stamp; the run left no record"))
    last = max(attempts, default=(None, None, "no attempt is recorded"), key=lambda a: _instant(a[0]) or datetime.min.replace(tzinfo=timezone.utc))
    age = _instant(verified_at)
    out: dict[str, Any] = {"backup": {
        "last_verified_at": verified_at, "last_attempt_at": last[0], "last_attempt_outcome": last[1], "last_attempt_basis": last[2],
        "unfinished_copies": seen["unverified"], "age_days": round((now - age).total_seconds() / 86400, 2) if age else None}}
    if age is None:
        out["backup"]["reason"] = "no verified copy exists"
    status = protection.read_status(roots.csd_backup)
    if status:
        copies = {role: {k: v for k, v in copy.items() if k != "path"} for role, copy in (status.get("copies") or {}).items()}
        out["fixity"] = {**_pick(status, "updated_utc", "attention", "note"), "copies": copies}
    else:
        out.update(fixity=None, fixity_reason=f"no fixity rotation has run yet ({protection.STATUS} is absent)")
    return out


def _cycle(status: Mapping[str, Any]) -> dict[str, Any]:
    out = {**_pick(status, "at", "outcome", "consecutive_failures", "blocker", "attention", "seconds"), "refused": None,
           "verify": (status.get("steps") or {}).get("verify"), "waiting": status.get("waiting")}
    if "attention" not in status:
        out["attention_reason"] = "this version of the cycle does not write it"
    refused = status.get("refused")
    if isinstance(refused, dict) and refused.get("count") is not None:
        out["refused"] = _pick(refused, "count", "by_reason")
    else:
        out["refused_reason"] = str(refused.get("error")) if isinstance(refused, dict) else "the last cycle recorded no refused documents (its version or its outcome)"
    return out


def _contract(roots: Roots) -> dict[str, Any]:
    pin = _read_json(roots.config / "config" / "crosscorpus" / "contract_pins.json")["contracts"]["crosscorpus-scientific-dataset/v1"]
    adoption = pin.get("joint_adoption") or {}
    return {"activated": adoption.get("activated"), "status": pin.get("status"), "digest": pin.get("bundle_sha256"),
            "decision_record": (adoption.get("activation") or {}).get("coprepan_record") or adoption.get("coprepan_record")}


def csd_block(roots: Roots, out: Path, stock_doc: Mapping[str, Any] | None, now: datetime) -> dict[str, Any]:
    base = roots.runtime / "csd"
    status = _read_json(base / "status" / "csd_cycle_status.json")
    head = status.get("state")
    if head is None:                                       # a failed or waiting cycle names no state: the last one that did
        head = next((r["state"] for r in reversed(_tail_rows(base / "status" / "csd_cycle_log.jsonl")) if r.get("state")), None)
    block: dict[str, Any] = {"source": "csd/status, csd/store/releases", "source_root": "RUNTIME", "as_of": status.get("at"), "cycle": _cycle(status)}
    try:
        if head is None:
            raise LookupError("no cycle names a working state")
        manifest, digest = _manifest(roots, head)
        block["working_state"] = {"state_id": head, "key": f"ws-{manifest['membership_sha256'][:16]}", "membership_sha256": manifest["membership_sha256"],
                                  "manifest_sha256": digest, "documents": manifest["documents"], "at": manifest["frozen_utc"]}
        block["working_state"].update(composition_file(roots, out, head, manifest, digest, block["working_state"]["key"]))
    except (OSError, ValueError, KeyError, LookupError) as error:
        block.update(working_state=None, working_state_reason=roots.scrub(_cause(error)))
    block["releases"], unreadable = [], []
    for name in sorted(os.listdir(base / "store" / "releases")):
        if WORKING_STATE.match(name):                      # hundreds of them; a release is never named like one
            continue
        try:
            if _manifest(roots, name)[0]["freeze_kind"] == "release":
                block["releases"].append(_release(roots, out, name))
        except (OSError, ValueError, KeyError) as error:
            unreadable.append({"state_id": name, "reason": roots.scrub(_cause(error))})
    block["releases"].sort(key=lambda r: r["frozen_at"], reverse=True)
    block["unreadable_states"] = unreadable
    try:
        block["contract"] = _contract(roots)
    except (OSError, ValueError, KeyError) as error:
        block.update(contract=None, contract_reason=roots.scrub(_cause(error)))
    state = block["working_state"]
    if stock_doc is None or state is None:
        block.update(stock_difference=None, stock_difference_reason="the stock or the working state cannot be read")
    else:
        documents = sum(c["documents"] for c in stock_doc["countries"])
        refused = (block["cycle"]["refused"] or {}).get("count")
        block["stock_difference"] = {"stock_documents": documents, "csd_documents": state["documents"], "difference": documents - state["documents"],
                                     "refused": refused, "stock_at": stock_doc.get("data_as_of"), "csd_at": state["at"],
                                     "note": "two populations at two times: the stock of the quarter and the whole working state, which is "
                                             "frozen once a day; what was processed since then is in the stock and waits for the next state"}
        if refused is None:
            block["stock_difference"]["refused_reason"] = block["cycle"]["refused_reason"]
    try:
        block.update(_csd_backups(roots, now))
    except (OSError, ValueError) as error:
        block.update(backup=None, backup_reason=roots.scrub(_cause(error)), fixity=None, fixity_reason=roots.scrub(_cause(error)))
    return block


# --- qualification -------------------------------------------------------------------------------------------------------


def load_qualification(path: Path) -> dict[str, Any]:
    """The curated table. Fail-closed: a row without a source, or with an evidence kind outside the vocabulary, is refused."""
    doc = _read_json(path)
    if doc.get("schema") != QUALIFICATION_SCHEMA:
        raise ExportRefused(f"{path.name}: not a {QUALIFICATION_SCHEMA}")
    keys = {"component", "instrument", "status", "evidence_kind", "result", "limitation", "source"}
    for row in doc["components"]:
        if set(row) != keys or not all(isinstance(v, str) and v for v in row.values()):
            raise ExportRefused(f"{path.name}: a component has exactly the non-empty fields {sorted(keys)}: {row.get('component')!r}")
        if row["evidence_kind"] not in EVIDENCE_KINDS:
            raise ExportRefused(f"{path.name}: {row['component']}: evidence_kind {row['evidence_kind']!r} is not one of {EVIDENCE_KINDS}")
    if any(set(d) != {"id", "text", "source"} for d in doc["validation_debts"]) or set(doc["human_review"]) != {"state", "reason"}:
        raise ExportRefused(f"{path.name}: a debt is id, text, source; human_review is state, reason")
    return doc


def _preservation_debt(roots: Roots) -> list[dict[str, str]]:
    """What the newest preserved copy was NOT verified for, said wherever the debts are listed (CPD-0070)."""
    if roots.csd_backup is None:
        return []
    from .csd import preserve

    last = preserve.read_state(roots.csd_backup).get("last_preserved") or {}
    missing = last.get("other_states_not_verified")
    if not missing:
        return []
    return [{"id": "PRESERVATION/historical-states",
             "text": f"PRESERVATION copy of {last.get('date')}: every file is byte-verified and the release, base and head states are verified "
                     f"on it; {missing} of {last.get('other_states')} historical working states are not state-verified there.",
             "source": "csd_backup/preserve_state.json"}]


def qualification_block(roots: Roots, table: Mapping[str, Any], processing: Mapping[str, Any], now: datetime) -> dict[str, Any]:
    from . import source_monitor

    holds = [h for h in source_monitor.holds(roots.config) if not h.get("to") or (_instant(h["to"]) or now) > now]
    out = {"source": f"{QUALIFICATION_PATH}, {source_monitor.HOLDS_PATH}", "source_root": "REPOSITORY", "as_of": table["as_of"],
           "components": table["components"],
           "holds": [{"id": h["hold_id"], "outlet_id": h["outlet_id"], "reason": h["reason"], "since": h.get("opened_at"), "kind": h.get("kind"),
                      "decision": h.get("decision")} for h in holds],
           "escalated": processing.get("escalated"), "human_review": table["human_review"]}
    if out["escalated"] is None:
        out["escalated_reason"] = "the processing block does not state it"
    return out


# --- storage -------------------------------------------------------------------------------------------------------------


def storage_block(roots: Roots, now: datetime) -> dict[str, Any]:
    from . import local_first, primary_backup, resource_policy

    policy = resource_policy.load_policy(resource_policy.default_policy_path(roots.config))
    volumes, measured = [], []
    for role, root in (("RUNTIME", roots.runtime), ("SPOOL", roots.spool), ("BACKUP", roots.backup)):
        probe = storage_roots.probe(root) if root is not None else None
        entry = {"role": role, "path_label": root.drive or root.anchor if root is not None else None, "free_bytes": probe.free_bytes if probe else None,
                 "total_bytes": probe.total_bytes if probe else None, "floor_bytes": policy.free_space_floor_bytes.get(role)}
        if entry["free_bytes"] is None:
            entry["reason"] = roots.reasons.get(role) or "the root does not answer"
        volumes.append(entry)
    volumes.append({"role": "PRESERVATION", "path_label": None, "free_bytes": None, "total_bytes": None, "floor_bytes": None,
                    "reason": "the preservation share is never contacted by this export"})
    record = policy.as_record()
    out: dict[str, Any] = {"source": "config/resource_policy.json, the volumes, the backup records", "source_root": "REPOSITORY", "as_of": _iso(now),
                           "volumes": volumes, "policy_version": policy.version, "limits": _pick(record, "pending", "local_first", "backup")}
    if out["limits"]["local_first"] is None:
        out["limits"]["local_first_reason"] = "this version of the policy has no local-first section"
    if roots.spool is None:
        out.update(spool=None, spool_reason=roots.reasons.get("SPOOL"))
    else:
        out["spool"] = {"pending": sum(1 for n in local_first.pending_record_names(roots.spool) if n.endswith(".json")), "bytes": None,
                        "bytes_reason": "no producer records it, and this export measures no directory",
                        "note": "records of spooled objects not yet released; a record stands until the release, also after its pack was preserved"}
    receipt = primary_backup.read_receipt(roots.backup) if roots.backup is not None else None
    if receipt is None:
        out.update(raw_backup=None, raw_backup_reason=roots.reasons.get("BACKUP") or "no readable backup receipt")
    else:
        health = primary_backup.backup_health(roots.backup, now=now, calendar=policy.calendar, failure_hours=policy.backup["receipt_failure_hours"])
        out["raw_backup"] = {"ok": receipt.get("verified_against_primary") is True and not receipt.get("problems"), "at": receipt.get("written_at"),
                             **_pick(receipt, "objects", "bytes"), "oldest_verification_age_days": (health.get("fixity") or {}).get("oldest_verification_age_days"),
                             "restore_test": health.get("restore_evidence"), "mode": receipt.get("mode"), "level": health["level"], "reasons": health["reasons"]}
        measured.append({"class": "raw data of the preservation primary, as backed up", "bytes": receipt.get("bytes"), "at": receipt.get("written_at"),
                         "source": "BACKUP:_backup/backup_receipt.json"})
    if roots.csd_backup is not None:
        from .csd import backup

        newest = backup.newest_verified(roots.csd_backup)
        if newest:
            measured.append({"class": "scientific dataset, newest verified backup copy", "bytes": newest[1].get("bytes_copied"), "at": newest[1].get("at"),
                             "source": f"CSD_BACKUP:{newest[0]}/{backup.RECORD}"})
    out["measured"] = measured
    return out


# --- the export ----------------------------------------------------------------------------------------------------------


def _drop_unreferenced(out: Path, key: str) -> list[str]:
    """Remove this export's own composition files of working states other than ``key``. Releases and every other file stay."""
    dropped = []
    for path in sorted((out / COMPOSITION_DIRECTORY).glob("ws-*.json")):
        if re.fullmatch(r"ws-[0-9a-f]{16}\.json", path.name) and path.stem != key:
            try:
                path.unlink()
            except OSError:                                # a reader holds it: the next export removes it
                continue
            dropped.append(path.name)
    return dropped


def export(roots: Roots, out: Path | None = None, *, now: datetime | None = None) -> dict[str, Any]:
    """Write the export and return the status document. The status file is written last, so it never names a composition that is not there; a
    working state's file is dropped only after the status file that no longer names it."""
    started = time.perf_counter()
    now = now or datetime.now(timezone.utc)
    out = output_directory(roots, out)
    out.mkdir(parents=True, exist_ok=True)
    previous = _own_json(out / STATUS_FILE, STATUS_SCHEMA)
    seconds: dict[str, float] = {}

    def block(name: str, source: str, make: Callable[[], dict[str, Any]]) -> dict[str, Any]:
        begun = time.perf_counter()
        try:
            return {"available": True, **make()}
        except Exception as error:  # noqa: BLE001 -- one failed block never prevents the others
            return {"available": False, "reason": roots.scrub(_cause(error)), "source": source}
        finally:
            seconds[name] = round(time.perf_counter() - begun, 3)

    outlets: dict[str, Mapping[str, Any]] = {}
    stock_file: list[tuple[str, dict[str, Any]]] = []
    series: dict[str, Any] = {}

    def registry_() -> dict[str, Any]:
        outlets.update(_registry_outlets(roots))
        return registry_block(roots, outlets)

    def stock_() -> dict[str, Any]:
        stock_file.append(newest_stock(roots))
        series.update(stock_series(roots, out))
        if not outlets:
            raise LookupError("the registry cannot be read: which countries belong to the stock is unknown")
        return stock_block(*stock_file[0], {o["country_id"] for o in outlets.values()}, series, now)

    def qualification_() -> dict[str, Any]:
        return qualification_block(roots, load_qualification(storage_roots.CHECKOUT / QUALIFICATION_PATH), doc["processing"], now)

    def csd_() -> dict[str, Any]:
        found = csd_block(roots, out, stock_doc, now)
        try:
            found["validation_debts"] = [*load_qualification(storage_roots.CHECKOUT / QUALIFICATION_PATH)["validation_debts"],
                                         *_preservation_debt(roots)]
        except (OSError, ValueError, KeyError, ExportRefused) as error:
            found.update(validation_debts=None, validation_debts_reason=roots.scrub(_cause(error)))
        return found

    doc: dict[str, Any] = {"schema": STATUS_SCHEMA, "generated_at": _iso(now), "definitions": DEFINITIONS}
    doc["registry"] = block("registry", "config/outlet_registry.json", registry_)
    doc["stock"] = block("stock", "scientific/stock/history", stock_)
    stock_doc = stock_file[0][1] if stock_file else None
    doc["quarters"] = quarters_block(stock_doc["quarter"], series, closing_stocks(roots)) if stock_doc and series else []
    doc["intakes"] = block("intakes", "intake", lambda: intakes_block(roots, previous))
    doc["acquisition"] = block("acquisition", "config/acquisition_policy.json", lambda: acquisition_block(roots, doc["intakes"]))
    doc["processing"] = block("processing", "scientific", lambda: processing_block(roots, stock_doc))
    doc["worker"] = block("worker", "work/preservation_worker", lambda: worker_block(roots, doc["intakes"], now))
    doc["raw_copies"] = block("raw_copies", "intake/*/units", lambda: raw_copies_block(doc["intakes"]))
    doc["csd"] = block("csd", "csd", csd_)
    doc["qualification"] = block("qualification", QUALIFICATION_PATH, qualification_)
    doc["storage"] = block("storage", "config/resource_policy.json", lambda: storage_block(roots, now))
    doc.update(blocks_seconds=seconds, seconds=round(time.perf_counter() - started, 3))
    write_bytes_atomic(out / STATUS_FILE, record_json(doc))
    state = doc["csd"].get("working_state") or {}
    if state.get("composition_file"):
        _drop_unreferenced(out, state["key"])
    return doc


__all__ = ["Roots", "ExportRefused", "resolve_roots", "output_directory", "export", "compose", "layers_key", "load_qualification",
           "STATUS_SCHEMA", "COMPOSITION_SCHEMA", "STATUS_FILE", "EVIDENCE_KINDS"]
