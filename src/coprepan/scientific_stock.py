"""The scientific stock (``coprepan-scientific-stock/v1`` of ``exchange/v1``): what regular processing has made of the intake so
far, per country, outlet and publication month of a quarter -- the runtime figure acquisition steers on (exchange/v1 of CPD-0059; this producer: CPD-0060). Runtime data,
never a change of plan; no database: a write-once JSON file per state under ``<workspace>/scientific/stock/history/``.

What counts (the shared counting rule, no new word definition): the BODY parser words (``crosscorpus-token-denominator/v2``,
text type ``body``; ``nlp.parser_words_by_text_type.body`` of the processing ledger) of a document whose last processing row is
``DONE_ANNOTATED`` -- in the quarter by its publication date (``publication-date/1``), positive under the adopted CORE, and
covered by no scientific hold **now** (the register as it stands when the stock is made). A document counts once: by its
``document_id`` (outlet and canonical address key), the newest fetch. REJECT, UNSURE, held, date-held and unprocessed documents
are counted beside the stock, never in it. Exact text reuse (the same canonical BODY under two documents, ``text-reuse/2``) is shown
separately and not subtracted: only the qualified reuse rules decide about multiple adoptions.

Pending: the due documents of admitted runs per outlet, with an expected yield from the outlet's own processed documents of the
quarter (``n >= 30``), else its country's, else the lower quartile of the panel -- flagged, kept apart from the stock.
"""

from __future__ import annotations

import json
import statistics
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Iterable, Mapping

from . import adoption, core_pipeline, own_material as OM, quota, registry as R, source_monitor
from . import scientific_processing as SP
from .quarter import Quarter, quarter_of

COUNTING_RULE = "crosscorpus-token-denominator/v2"
COUNTED_TEXT_TYPE = "body"
# the target per country and calendar quarter is quota.target_for(quarter): 2.0 M up to 2026-Q4, 2.5 M from 2027-Q1, when
# there is also a ceiling (CPD-0092)
MIN_YIELD_DOCUMENTS = 30
REWRITE_MINUTES = 60                       # an unchanged stock is written again only when the newest file is this old
IDENTITY = "identity.jsonl"                # <workspace>/scientific/: document identity of rows written before scientific-processing/3
STOCK_VERSION = "scientific-stock/1"
_STATES = (SP.DONE_ANNOTATED, SP.DONE_NOT_CORE, SP.HELD, SP.HELD_DATE, SP.ESCALATED)


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _iso(value: datetime) -> str:
    return value.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def identities(workspace: core_pipeline.Workspace) -> dict[str, dict[str, Any]]:
    """``{fetch_id: {document_id, fetch_started_at, body_canonical_sha256}}`` of rows written before ``scientific-processing/3``."""
    path = SP.ledger_path(workspace).parent / IDENTITY
    out: dict[str, dict[str, Any]] = {}
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                row = json.loads(line)
                out[row["fetch_id"]] = row
    return out


def _country(root: Path) -> dict[str, str]:
    registry = json.loads((root / "config" / "outlet_registry.json").read_text(encoding="utf-8"))
    return {o["outlet_id"]: o["country_id"] for o in registry["outlets"]}


def _words(row: Mapping[str, Any]) -> int:
    return int(((row.get("nlp") or {}).get("parser_words_by_text_type") or {}).get(COUNTED_TEXT_TYPE) or 0)


def _in_quarter(text: str | None, quarter: Quarter) -> bool:
    try:
        return text is not None and quarter_of(date.fromisoformat(text[:10])) == quarter
    except ValueError:
        return False


def _fetched_before(text: str | None, quarter: Quarter) -> bool:
    """Whether a fetch was made before the quarter had begun anywhere (UTC+14): its article can only count earlier."""
    try:
        fetched = datetime.fromisoformat(str(text).replace("Z", "+00:00"))
    except ValueError:
        return False
    return quarter_of((fetched + timedelta(hours=14)).date()) < quarter


def _fetched_after(text: str | None, quarter: Quarter) -> bool:
    """Whether a fetch was made after the quarter had ended everywhere (UTC-12): a later quarter's run made it."""
    try:
        fetched = datetime.fromisoformat(str(text).replace("Z", "+00:00"))
    except ValueError:
        return False
    return quarter_of((fetched - timedelta(hours=12)).date()) > quarter


def csd_refused(workspace: core_pipeline.Workspace) -> dict[str, Any]:
    """Annotated documents that this stock counts and the scientific dataset (CSD) refuses, with their reasons, as the CSD cycle last
    reported them (``<workspace>/csd/status/csd_cycle_status.json``, ``refused``; 2026-12-22, OPS-4). The stock counts them; the dataset
    does not contain them: this says so. ``reported: false`` when no cycle status exists (a workspace without a CSD)."""
    path = workspace.root / "csd" / "status" / "csd_cycle_status.json"
    try:
        status = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {"reported": False, "note": "no CSD cycle status in this workspace"}
    refused = status.get("refused")
    if not isinstance(refused, Mapping):
        return {"reported": False, "note": "the last CSD cycle status carries no refusal report", "cycle_at": status.get("at")}
    return {"reported": True, "count": refused.get("count"), "by_reason": refused.get("by_reason") or {},
            "documents": refused.get("documents") or [], "cycle_at": status.get("at"), "cycle_outcome": status.get("outcome"),
            "note": "counted in this stock, not in the scientific dataset: the analysis contract refuses them (reason per document)"}


def compute(workspace: core_pipeline.Workspace, scope: SP.Scope, *, now: datetime | None = None, planned: Mapping[str, Any] | None = None,
            rows: list[Mapping[str, Any]] | None = None, holds=None, root: Path = SP._REPOSITORY,
            view: SP.LedgerView | None = None, quarter: Quarter | None = None) -> dict[str, Any]:
    """The stock document (without ``generated_at``-dependent file name). ``planned`` is a :func:`SP.plan` result (its due list is
    the pending part); ``rows`` the processing ledger, else it is read through ``view`` (the caller's, or one of its own) -- once,
    for the stock and for the plan."""
    now = now or _now()
    quarter = quarter or quarter_of(now.date())
    digest = None                                  # rows handed in: the stock does not say which bytes they are
    if rows is None:
        view = SP.LedgerView(SP.ledger_path(workspace)) if view is None else view
        rows, digest = view.rows(), view.sha256
    holds = source_monitor.holds(root) if holds is None else holds
    planned = SP.plan(workspace, scope, check_units=False, view=view) if planned is None else planned
    country = _country(root)
    conditioned, verdicts = OM.state(R.load_registry(root / "config" / "outlet_registry.json"), root)
    known = identities(workspace)
    last = SP.last_state(rows, SP.versions_of(scope))

    def ident(fetch_id: str, row: Mapping[str, Any], key: str):
        return row.get(key) if row.get(key) is not None else (known.get(fetch_id) or {}).get(key)

    states: dict[str, int] = {}
    core_decisions: dict[str, int] = {}
    held_now = date_held = 0
    counted: dict[str, dict[str, Any]] = {}        # document_id -> chosen row
    duplicates = identity_missing = outside = 0
    processed_in_quarter: dict[str, list[int]] = {}   # outlet -> [documents, qualified words] for the yield
    runs: set[str] = set()
    for fetch_id, row in last.items():
        state = row["state"]
        states[state] = states.get(state, 0) + 1
        runs.add(row["run_id"])
        decision = (row.get("core") or {}).get("decision")
        if decision:
            core_decisions[decision] = core_decisions.get(decision, 0) + 1
        started = ident(fetch_id, row, "fetch_started_at")
        if state in _STATES and _in_quarter(started, quarter):
            tally = processed_in_quarter.setdefault(row["outlet_id"], [0, 0])
            tally[0] += 1
        if state == SP.HELD_DATE:
            date_held += 1
        if state != SP.DONE_ANNOTATED:
            continue
        if ((started is not None and source_monitor.is_held(row["outlet_id"], started, holds))
                or OM.blocks(row, conditioned=conditioned, verdicts=verdicts)):
            held_now += 1
            continue
        published = (row.get("publication_date") or {}).get("date")
        if not _in_quarter(published, quarter):
            outside += 1
            continue
        document = ident(fetch_id, row, "document_id")
        if document is None:
            identity_missing += 1
            document = f"fetch:{fetch_id}"
        chosen = {**row, "_document": document, "_started": started or "", "_body": ident(fetch_id, row, "body_canonical_sha256")}
        prior = counted.get(document)
        if prior is not None:
            duplicates += 1
            if prior["_started"] >= chosen["_started"]:
                continue
        counted[document] = chosen
    cells: dict[tuple[str, str, str], list[int]] = {}
    for document, row in counted.items():
        words = _words(row)
        key = (country.get(row["outlet_id"], "unknown"), row["outlet_id"], row["publication_date"]["date"][:7])
        cell = cells.setdefault(key, [0, 0])
        cell[0] += words
        cell[1] += 1
        if _in_quarter(row["_started"], quarter):
            processed_in_quarter.setdefault(row["outlet_id"], [0, 0])[1] += words
    table = [{"country_id": c, "outlet_id": o, "month": m, "body_words": w, "documents": d} for (c, o, m), (w, d) in sorted(cells.items())]
    countries: dict[str, dict[str, Any]] = {}
    for line in table:
        entry = countries.setdefault(line["country_id"], {"body_words": 0, "documents": 0})
        entry["body_words"] += line["body_words"]
        entry["documents"] += line["documents"]
    # CPD-0068: what of the stock rests on documents processed from a *local* unit (raw data verified locally, not yet preserved on
    # the share). Counted in the stock all the same -- so that the country balance does not over-collect during an outage -- and shown
    # apart, per country. The basis is computed from the ledger and the admitted units, not stored in a row a second time.
    basis = SP.current_raw_basis(workspace, rows, root=root)
    for entry in countries.values():
        entry["local_basis"] = {"documents": 0, "words": 0}
    local_documents = 0
    for row in counted.values():
        if basis.get(row["fetch_id"]) == SP.LOCAL_VERIFIED:
            tally = countries[country.get(row["outlet_id"], "unknown")]["local_basis"]
            tally["documents"] += 1
            tally["words"] += _words(row)
            local_documents += 1
    # exact reuse among the counted documents: shown, not subtracted
    by_body: dict[str, list[dict[str, Any]]] = {}
    for row in counted.values():
        if row["_body"]:
            by_body.setdefault(row["_body"], []).append(row)
    groups = [g for g in by_body.values() if len(g) > 1]
    reuse = {"rule": "text-reuse/2 exact (same canonical BODY, different documents)", "subtracted": False,
             "groups": len(groups), "documents": sum(len(g) for g in groups),
             "cross_outlet_groups": sum(1 for g in groups if len({r["outlet_id"] for r in g}) > 1),
             "body_words_in_later_copies": sum(sum(_words(r) for r in sorted(g, key=lambda r: r["_started"])[1:]) for g in groups),
             "documents_with_body_digest": sum(1 for r in counted.values() if r["_body"]), "documents_counted": len(counted)}
    # CPD-0092: per country the words of the later copies, which the target does not count (the ceiling does)
    for entry in countries.values():
        entry["exact_copy_words"] = 0
    for group in groups:
        for row in sorted(group, key=lambda r: r["_started"])[1:]:
            countries[country.get(row["outlet_id"], "unknown")]["exact_copy_words"] += _words(row)
    target, ceiling = quota.target_for(quarter.label), quota.ceiling_for(quarter.label)
    # yields and pending
    def ratio(tally):
        return tally[1] / tally[0] if tally and tally[0] >= MIN_YIELD_DOCUMENTS else None

    own = {o: ratio(t) for o, t in processed_in_quarter.items()}
    pooled: dict[str, list[int]] = {}
    for outlet, tally in processed_in_quarter.items():
        p = pooled.setdefault(country.get(outlet, "unknown"), [0, 0])
        p[0] += tally[0]
        p[1] += tally[1]
    observed = sorted(v for v in own.values() if v is not None)
    panel_low = statistics.quantiles(observed, n=4)[0] if len(observed) >= 4 else (observed[0] if observed else None)
    pending: dict[str, int] = {}
    for record in planned["due"]:
        runs.add(record["run_id"])                        # accounted whatever its quarter: no controller counts it again
        if not (_fetched_before(record.get("fetch_started_at"), quarter) or _fetched_after(record.get("fetch_started_at"), quarter)):
            pending[record["outlet_id"]] = pending.get(record["outlet_id"], 0) + 1
    outlets = []
    for outlet in sorted(set(processed_in_quarter) | set(pending)):
        per, basis = own.get(outlet), "outlet"
        if per is None:
            per, basis = ratio(pooled.get(country.get(outlet, "unknown"))), "country_fallback"
        if per is None:
            per, basis = panel_low, "panel_lower_quartile"
        if per is None:
            basis = "none"
        n = pending.get(outlet, 0)
        outlets.append({"outlet_id": outlet, "country_id": country.get(outlet, "unknown"), "pending_documents": n,
                        "expected_additional_body_words": int(round(n * per)) if per is not None else 0,
                        "yield_body_words_per_fetched_document": round(per, 1) if per is not None else None,
                        "estimate_flag": basis, "processed_documents_in_quarter": (processed_in_quarter.get(outlet) or [0, 0])[0]})
    processed_at = [r.get("processed_at") for r in rows if r.get("processed_at")]
    pending_words = sum(o["expected_additional_body_words"] for o in outlets)
    units = planned.get("units") or {}
    return {
        "schema": "coprepan-scientific-stock/v1", "stock_version": STOCK_VERSION, "quarter": quarter.label,
        "counting_rule": COUNTING_RULE, "counted_text_type": COUNTED_TEXT_TYPE,
        "data_as_of": max(processed_at) if processed_at else None,
        "valid_until_hint": None,
        "pipeline": {"scope_version": scope.version, "carried_over": sorted(scope.carries), "core": "content-quality (adopted, per row)",
                     "extractor": adoption.EXTRACTOR, "publication_date": "publication-date/1",
                     **({"extractor_by_outlet": dict(adoption.EXTRACTOR_BY_OUTLET)} if adoption.EXTRACTOR_BY_OUTLET else {})},
        "target_body_words_per_country": target,
        **({} if ceiling is None else {"ceiling_body_words_per_country": ceiling}),
        "countries": [{"country_id": c, **v, "attainment": round(v["body_words"] / target, 4)} for c, v in sorted(countries.items())],
        "rows": table,
        "outlets": outlets,
        "pending": {"documents": sum(pending.values()), "expected_additional_body_words": pending_words,
                    "note": "an estimate from observed yields, never part of the stock"},
        "beside_the_stock": {"states": dict(sorted(states.items())), "core_decisions": dict(sorted(core_decisions.items())),
                             "held_now": held_now, "held_publication_date": date_held,
                             "annotated_published_outside_the_quarter": outside, "technical_duplicates": duplicates},
        "text_reuse": reuse,
        "completeness": {"backlog": planned["backlog"], "units_admitted": units.get("admitted", 0),
                         "units_refused": len(units.get("refused") or []), "units_unchecked": units.get("unchecked", 0),
                         "rows_without_document_identity": identity_missing, "documents_local_basis": local_documents,
                         "escalated": len(planned.get("escalated") or []),
                         "csd_refused": csd_refused(workspace)},
        "ledger": {"rows": len(rows), "sha256": digest},
        "runs_accounted": sorted(runs),
    }


def _content(doc: Mapping[str, Any]) -> str:
    return json.dumps({k: v for k, v in doc.items() if k not in ("generated_at", "valid_until")}, sort_keys=True)


def write(workspace: core_pipeline.Workspace, scope: SP.Scope, *, now: datetime | None = None, planned=None, force: bool = False,
          view: SP.LedgerView | None = None) -> dict[str, Any]:
    """Make the stock and write it as a new history file (write-once, atomic) -- unless it is unchanged and the newest file is
    younger than :data:`REWRITE_MINUTES`. Returns ``{"written": path | None, ...}``. The file validates as ``exchange/v1`` reads it."""
    from . import exchange as X  # noqa: PLC0415

    now = now or _now()
    doc = compute(workspace, scope, now=now, planned=planned, view=view)
    doc["generated_at"] = _iso(now)
    doc["valid_until"] = _iso(now + X.STOCK_MAX_AGE)
    doc.pop("valid_until_hint", None)
    doc["data_as_of"] = doc["data_as_of"] or doc["generated_at"]
    X.validate_stock(doc)
    directory = X.stock_directory(workspace.root)
    newest = sorted(directory.glob("*.json"), reverse=True)[:1] if directory.is_dir() else []
    if newest and not force:
        try:
            before = json.loads(newest[0].read_text(encoding="utf-8"))
            age = now - datetime.fromisoformat(before["generated_at"].replace("Z", "+00:00"))
            if _content(before) == _content(doc) and age < timedelta(minutes=REWRITE_MINUTES):
                return {"written": None, "reason": "unchanged", "newest": newest[0].name}
        except (OSError, ValueError, KeyError):
            pass
    directory.mkdir(parents=True, exist_ok=True)
    target = directory / f"{now.astimezone(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}.json"
    if target.exists():
        return {"written": None, "reason": "a stock of this second exists", "newest": target.name}
    temporary = directory / f".{target.name}.tmp"
    temporary.write_text(json.dumps(doc, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    temporary.replace(target)
    return {"written": str(target), "quarter": doc["quarter"], "countries": doc["countries"], "pending": doc["pending"]}


def closing_directory(runtime, quarter_label: str):
    """Closing snapshots of a past quarter lie beside the history, never in it: its readers take the newest file as current."""
    from . import exchange as X  # noqa: PLC0415

    return X.stock_directory(runtime).parent / "closing" / quarter_label


def write_closing(workspace: core_pipeline.Workspace, scope: SP.Scope, *, now: datetime | None = None, planned=None,
                  view: SP.LedgerView | None = None) -> dict[str, Any]:
    """The stock of the **previous** quarter, written while its backlog drains and once a day after (CPD-0085): a document
    fetched before the turn and processed after it counts there. Nothing is written for a quarter that had no stock."""
    from . import exchange as X  # noqa: PLC0415

    now = now or _now()
    current = quarter_of(now.date())
    previous = quarter_of(current.start - timedelta(days=1))
    directory = closing_directory(workspace.root, previous.label)
    names = sorted(directory.glob("*.json")) if directory.is_dir() else []
    before = json.loads(names[-1].read_text(encoding="utf-8")) if names else None
    if before is None:
        history = X.stock_directory(workspace.root)
        start = current.start.strftime("%Y%m%d")
        earlier = sorted(p for p in history.glob("*.json") if p.name < start) if history.is_dir() else []
        if not earlier or json.loads(earlier[-1].read_text(encoding="utf-8")).get("quarter") != previous.label:
            return {"written": None, "reason": "no stock of the previous quarter", "quarter": previous.label}
        age = None
    else:
        age = now - datetime.fromisoformat(before["generated_at"].replace("Z", "+00:00"))
        if not before["pending"]["documents"] and age < timedelta(hours=24):
            return {"written": None, "reason": "drained", "quarter": previous.label}
    doc = compute(workspace, scope, now=now, planned=planned, view=view, quarter=previous)
    doc["generated_at"] = _iso(now)
    doc["valid_until"] = _iso(now + X.STOCK_MAX_AGE)
    doc.pop("valid_until_hint", None)
    doc["data_as_of"] = doc["data_as_of"] or doc["generated_at"]
    X.validate_stock(doc)
    if before is not None and doc["pending"]["documents"] and _content(before) == _content(doc) and age < timedelta(minutes=REWRITE_MINUTES):
        return {"written": None, "reason": "unchanged", "quarter": previous.label}
    directory.mkdir(parents=True, exist_ok=True)
    target = directory / f"{now.astimezone(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}.json"
    if target.exists():
        return {"written": None, "reason": "a stock of this second exists", "quarter": previous.label}
    temporary = directory / f".{target.name}.tmp"
    temporary.write_text(json.dumps(doc, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    temporary.replace(target)
    return {"written": str(target), "quarter": previous.label, "pending": doc["pending"]}


def backfill_identity(workspace: core_pipeline.Workspace, scope: SP.Scope, *, limit: int | None = None) -> dict[str, Any]:
    """Once, for rows written before ``scientific-processing/3``: the document identity, fetch time and canonical BODY digest of
    each terminal row that lacks them, read again from its sealed pack and appended to ``identity.jsonl``. Nothing is processed
    again: the extraction is re-run only to read its BODY, and its payload must be the one the row names."""
    from . import extraction as E, identity, pack, registry, text_reuse  # noqa: PLC0415
    from .canonical import sha256_bytes as digest  # noqa: PLC0415

    known = identities(workspace)
    last = SP.last_state(SP.ledger_rows(workspace), SP.versions_of(scope))
    wanted = {f: row for f, row in last.items() if row["state"] in _STATES and not row.get("document_id") and f not in known}
    if limit is not None:
        wanted = dict(sorted(wanted.items())[:limit])
    located = {r["fetch_id"]: r for r in SP.legacy_records(workspace, SP.unit_admissions(workspace, check=False)["named_packs"])}
    reg = registry.load_registry(SP._REPOSITORY / "config" / "outlet_registry.json")
    by_pack: dict[str, list[str]] = {}
    missing = []
    for fetch_id in wanted:
        if fetch_id in located:
            by_pack.setdefault(located[fetch_id]["_pack_id"], []).append(fetch_id)
        else:
            missing.append(fetch_id)
    target = SP.ledger_path(workspace).parent / IDENTITY
    written = mismatched = 0
    with target.open("a", encoding="utf-8", newline="\n") as out:
        for identifier, fetch_ids in sorted(by_pack.items()):
            sealed = workspace.packs / f"{identifier}.warc.gz"
            todo = set(fetch_ids)
            for entry in pack.scan(sealed, identifier):
                if entry.fetch_id not in todo:
                    continue
                record, row = located[entry.fetch_id], wanted[entry.fetch_id]
                key = identity.canonical_url_key(reg.url_rules(record["outlet_id"]), requested_url=record["request"]["requested_url"],
                                                 final_url=record["response"].get("final_url")).key
                line = {"fetch_id": entry.fetch_id, "document_id": identity.document_id(record["outlet_id"], key),
                        "fetch_started_at": record["fetch_started_at"], "body_canonical_sha256": None}
                if row["state"] == SP.DONE_ANNOTATED:
                    stored = pack.read_fetch_record(sealed, entry)
                    extracted = SP.replay_extractor(row).run(pack.read_body(sealed, entry), body_sha256=stored["body_sha256"],
                                                          **core_pipeline._extraction_arguments(stored))
                    if digest(extracted.payload) != row.get("extraction_payload_sha256"):
                        mismatched += 1
                        line["body_canonical_sha256_refused"] = "the extraction is not the one the row names"
                    else:
                        line["body_canonical_sha256"] = text_reuse.canonical_sha256(E.body_text(extracted.record["blocks"]))
                out.write(json.dumps(line, sort_keys=True) + "\n")
                written += 1
    return {"wanted": len(wanted), "written": written, "not_in_a_legacy_pack": len(missing), "extraction_mismatch": mismatched}


__all__ = ["compute", "write", "identities", "COUNTING_RULE", "STOCK_VERSION"]
