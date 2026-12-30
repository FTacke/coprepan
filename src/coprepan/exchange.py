"""``exchange/v1`` between a running intake and scientific processing (CPD-0059): two kinds of write-once file, each with one
writer. Neither side reads a file the other is still appending to or replacing.

**Unit** (acquisition → processing), ``<RUNTIME>/intake/<intake_id>/units/<run_id>.json``: one closed acquisition run (one cycle of
the controller), published once, only when every 2xx item answer of the run is ``RAW_PRESERVED`` -- promoted to the preservation
root and read back there, never a spool copy. It names its sealed packs with digest and size, and carries for each item what
processing would otherwise read from the request log and the discovery tables.

**Local unit** (CPD-0068), ``<RUNTIME>/intake/<intake_id>/units_local/<run_id>.json``: the same run while the share is away -- every
2xx item is ``RAW_PRESERVED`` or lies in a sealed pack with a verified second copy on another volume, at least one is not yet preserved.
Basis ``LOCAL_VERIFIED``; write-once; the regular unit of the run follows later and supersedes it (processing never takes both).

**Stock** (processing → acquisition), ``<RUNTIME>/scientific/stock/history/<YYYYMMDDTHHMMSSZ>.json``: the qualified BODY words of
the quarter per country, outlet and publication month, and -- kept apart from them -- what is fetched and not yet processed and
what it may still yield. A new file per version; the reader takes the newest valid one.

The stock steers where acquisition looks next. It never changes a plan, a ceiling or an authorisation.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Mapping

from . import naming
from .canonical import record_json, sha256_bytes, write_bytes_exclusive

UNIT_SCHEMA = "coprepan-acquisition-unit/v1"
STOCK_SCHEMA = "coprepan-scientific-stock/v1"
UNITS_DIRECTORY = "units"
# CPD-0068: a *local* unit -- a closed run whose 2xx items are verified locally (sealed workspace pack and a second, re-hashed copy
# in the spool on another volume) while some are not yet RAW_PRESERVED. Kept in a directory of its own so that every reader of
# ``units/`` is unchanged; superseded (never rewritten) by the regular unit of the same run once every item is RAW_PRESERVED.
LOCAL_UNIT_SCHEMA = naming.schema_id("exchange-local-unit", 1)
LOCAL_UNITS_DIRECTORY = "units_local"
RAW_PRESERVED, LOCAL_VERIFIED = "RAW_PRESERVED", "LOCAL_VERIFIED"          # the raw bases (``local_first`` names the same two)
RAW_BASES = (RAW_PRESERVED, LOCAL_VERIFIED)
LOCAL_VERIFICATION_METHOD = ("sealed workspace pack verified against its seal and both spool copies (pack and index) re-hashed against "
                             "the sealed manifest, the spool on another volume than the runtime workspace; not preserved on the share")
STOCK_DIRECTORY = ("scientific", "stock", "history")
STOCK_MAX_AGE = timedelta(hours=12)          # processing pauses in CO.RA.PAN's night window (up to 6.5 h)
VERIFICATION_METHOD = "promoted to the preservation root and re-read there; ledger state RAW_PRESERVED"
_FILE_NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,180}$")
_STOCK_NAME = re.compile(r"^\d{8}T\d{6}Z\.json$")
_QUARTER = re.compile(r"^\d{4}-Q[1-4]$")
_MONTH = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")

UNIT_KEYS = ("schema", "intake_id", "run_id", "authorization_id", "plan_sha256", "closed_at", "quarter_scope", "holdout",
             "verification", "backup_state", "counts", "packs", "items")
ITEM_KEYS = ("fetch_id", "pack_id", "outlet_id", "requested_url", "fetch_started_at", "status", "candidate_id", "feed_published",
             "selection")


class ExchangeError(ValueError):
    """A unit or a stock that is not what ``exchange/v1`` says."""


def _require(condition: bool, text: str) -> None:
    if not condition:
        raise ExchangeError(text)


def _instant(text: Any, what: str) -> datetime:
    _require(isinstance(text, str), f"{what} is not a text instant")
    try:
        value = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError as error:
        raise ExchangeError(f"{what} is not an instant: {text!r}") from error
    _require(value.tzinfo is not None, f"{what} states no time zone: {text!r}")
    return value


def _count(value: Any, what: str) -> int:
    _require(isinstance(value, int) and not isinstance(value, bool) and value >= 0, f"{what} is not a non-negative integer: {value!r}")
    return value


# --- units ---------------------------------------------------------------------------------------------


def units_directory(runtime: Path, intake_id: str) -> Path:
    return Path(runtime) / "intake" / intake_id / UNITS_DIRECTORY


def unit_path(runtime: Path, intake_id: str, run_id: str) -> Path:
    _require(bool(_FILE_NAME.match(run_id)), f"not a run id usable as a file name: {run_id!r}")
    return units_directory(runtime, intake_id) / f"{run_id}.json"


def validate_unit(unit: Mapping[str, Any]) -> None:
    """Raises :class:`ExchangeError` with the first thing that is wrong."""
    _require(isinstance(unit, Mapping) and set(unit) == set(UNIT_KEYS), f"a unit has exactly the fields {list(UNIT_KEYS)}")
    _require(unit["schema"] == UNIT_SCHEMA, f"not a {UNIT_SCHEMA}")
    for name in ("intake_id", "run_id", "authorization_id", "plan_sha256"):
        _require(isinstance(unit[name], str) and bool(unit[name]), f"{name} is missing")
    _instant(unit["closed_at"], "closed_at")
    _require(unit["holdout"] is False, "an intake unit is never a holdout")
    _require((unit["verification"] or {}).get("status") == "PASS", "a unit is published only when its verification passed")
    packs = {}
    for entry in unit["packs"]:
        _require(set(entry) == {"pack_id", "sha256", "bytes"} and len(entry["sha256"]) == 64, f"a pack is pack_id, sha256, bytes: {entry}")
        _count(entry["bytes"], "bytes")
        packs[entry["pack_id"]] = entry
    seen: set[str] = set()
    for item in unit["items"]:
        _require(set(item) == set(ITEM_KEYS), f"an item has exactly the fields {list(ITEM_KEYS)}")
        _require(item["pack_id"] in packs, f"{item['fetch_id']}: its pack is not named by the unit")
        _require(item["fetch_id"] not in seen, f"{item['fetch_id']}: twice in the unit")
        _require(200 <= _count(item["status"], "status") < 300, f"{item['fetch_id']}: only 2xx items are delivered")
        _instant(item["fetch_started_at"], "fetch_started_at")
        seen.add(item["fetch_id"])
    _require(_count(unit["counts"]["items_2xx"], "items_2xx") == len(unit["items"]) == _count(unit["counts"]["raw_preserved"], "raw_preserved"),
             "counts.items_2xx and counts.raw_preserved are the number of items")
    _count(unit["counts"]["item_fetches"], "item_fetches")


def write_unit(runtime: Path, unit: Mapping[str, Any]) -> Path:
    """Publish once. ``FileExistsError`` when the run's unit exists: a unit is never rewritten."""
    validate_unit(unit)
    path = unit_path(runtime, unit["intake_id"], unit["run_id"])
    path.parent.mkdir(parents=True, exist_ok=True)
    write_bytes_exclusive(path, record_json(dict(unit)))
    return path


def read_unit(path: Path) -> dict[str, Any]:
    try:
        unit = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise ExchangeError(f"{Path(path).name}: cannot be read: {error}") from error
    validate_unit(unit)
    return unit


def unit_files(runtime: Path, intake_id: str) -> list[Path]:
    directory = units_directory(runtime, intake_id)
    return sorted(path for path in directory.glob("*.json")) if directory.is_dir() else []


LOCAL_UNIT_KEYS = ("schema", "intake_id", "run_id", "authorization_id", "plan_sha256", "closed_at", "quarter_scope", "holdout", "raw_basis",
                   "verification", "counts", "packs", "items")


def local_units_directory(runtime: Path, intake_id: str) -> Path:
    return Path(runtime) / "intake" / intake_id / LOCAL_UNITS_DIRECTORY


def local_unit_path(runtime: Path, intake_id: str, run_id: str) -> Path:
    _require(bool(_FILE_NAME.match(run_id)), f"not a run id usable as a file name: {run_id!r}")
    return local_units_directory(runtime, intake_id) / f"{run_id}.json"


def validate_local_unit(unit: Mapping[str, Any]) -> None:
    """Raises :class:`ExchangeError` with the first thing that is wrong. Same items and packs as a regular unit; the differences are
    the schema, the basis (``LOCAL_VERIFIED``: nothing in it says *preserved*), the packs' own basis and counts that separate the
    items already ``RAW_PRESERVED`` from those only verified locally (at least one of them)."""
    _require(isinstance(unit, Mapping) and set(unit) == set(LOCAL_UNIT_KEYS), f"a local unit has exactly the fields {list(LOCAL_UNIT_KEYS)}")
    _require(unit["schema"] == LOCAL_UNIT_SCHEMA, f"not a {LOCAL_UNIT_SCHEMA}")
    for name in ("intake_id", "run_id", "authorization_id", "plan_sha256"):
        _require(isinstance(unit[name], str) and bool(unit[name]), f"{name} is missing")
    _instant(unit["closed_at"], "closed_at")
    _require(unit["holdout"] is False, "an intake unit is never a holdout")
    _require(unit["raw_basis"] == LOCAL_VERIFIED, f"a local unit's basis is {LOCAL_VERIFIED}")
    verification = unit["verification"] or {}
    _require(verification.get("status") == LOCAL_VERIFIED and bool(verification.get("method")),
             f"a local unit is published only when its local verification passed (status {LOCAL_VERIFIED}, with its method)")
    packs = {}
    for entry in unit["packs"]:
        _require(set(entry) == {"pack_id", "sha256", "bytes", "raw_basis"} and len(entry["sha256"]) == 64 and entry["raw_basis"] in RAW_BASES,
                 f"a pack of a local unit is pack_id, sha256, bytes, raw_basis ({RAW_BASES}): {entry}")
        _count(entry["bytes"], "bytes")
        packs[entry["pack_id"]] = entry
    seen: set[str] = set()
    for item in unit["items"]:
        _require(set(item) == set(ITEM_KEYS), f"an item has exactly the fields {list(ITEM_KEYS)}")
        _require(item["pack_id"] in packs, f"{item['fetch_id']}: its pack is not named by the unit")
        _require(item["fetch_id"] not in seen, f"{item['fetch_id']}: twice in the unit")
        _require(200 <= _count(item["status"], "status") < 300, f"{item['fetch_id']}: only 2xx items are delivered")
        _instant(item["fetch_started_at"], "fetch_started_at")
        seen.add(item["fetch_id"])
    counts = unit["counts"]
    total, preserved, local = (_count(counts["items_2xx"], "items_2xx"), _count(counts["raw_preserved"], "raw_preserved"),
                               _count(counts["local_verified"], "local_verified"))
    _require(total == len(unit["items"]) == preserved + local and local >= 1,
             "counts.items_2xx is the number of items, raw_preserved + local_verified; a local unit has at least one local_verified item")
    _require(any(entry["raw_basis"] == LOCAL_VERIFIED for entry in unit["packs"]), "a local unit names at least one pack that is only locally verified")
    _count(counts["item_fetches"], "item_fetches")


def write_local_unit(runtime: Path, unit: Mapping[str, Any]) -> Path:
    """Publish once. ``FileExistsError`` when the run's local unit exists: never rewritten."""
    validate_local_unit(unit)
    path = local_unit_path(runtime, unit["intake_id"], unit["run_id"])
    path.parent.mkdir(parents=True, exist_ok=True)
    write_bytes_exclusive(path, record_json(dict(unit)))
    return path


def read_local_unit(path: Path) -> dict[str, Any]:
    try:
        unit = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise ExchangeError(f"{Path(path).name}: cannot be read: {error}") from error
    validate_local_unit(unit)
    return unit


def local_unit_files(runtime: Path, intake_id: str) -> list[Path]:
    directory = local_units_directory(runtime, intake_id)
    return sorted(path for path in directory.glob("*.json")) if directory.is_dir() else []


def pack_mismatches(unit: Mapping[str, Any], packs_directory: Path) -> list[str]:
    """For the reader: which named packs of the unit are not the bytes the unit names."""
    wrong = []
    for entry in unit["packs"]:
        path = Path(packs_directory) / f"{entry['pack_id']}.warc.gz"
        try:
            data = path.read_bytes()
        except OSError:
            wrong.append(f"{entry['pack_id']}: no sealed pack")
            continue
        if len(data) != entry["bytes"] or sha256_bytes(data) != entry["sha256"]:
            wrong.append(f"{entry['pack_id']}: bytes differ from the unit")
    return wrong


# --- stock ---------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class OutletStock:
    pending_documents: int
    expected_additional_body_words: int
    yield_per_fetched_document: float | None
    processed_documents: int = 0          # processed documents of the quarter (CPD-0092); 0 for a stock without the field


@dataclass(frozen=True)
class Stock:
    quarter: str
    generated_at: datetime
    words: Mapping[tuple[str, str, str], int]          # (country_id, outlet_id, "YYYY-MM") -> qualified BODY words
    outlets: Mapping[str, OutletStock]
    runs_accounted: frozenset[str]
    name: str = ""
    sha256: str = ""
    # CPD-0068, additive: per country what of ``words`` rests on documents processed from a *local* unit (verified locally, the raw data
    # not yet preserved on the share): ``country_id -> (documents, body words)``. Informational -- the words are counted in ``words``
    # all the same, so that the country balance does not over-collect while the share is away. Empty for a stock without the field.
    local_basis: Mapping[str, tuple[int, int]] = field(default_factory=dict)
    # CPD-0092, additive: per country the words of ``words`` that are later exact copies of another document's BODY
    exact_copy_words: Mapping[str, int] = field(default_factory=dict)


def stock_directory(runtime: Path) -> Path:
    return Path(runtime).joinpath(*STOCK_DIRECTORY)


def validate_stock(doc: Mapping[str, Any], *, name: str = "", sha256: str = "") -> Stock:
    """The stock as acquisition reads it, or :class:`ExchangeError`. Fields beyond those read here are allowed.

    Required: ``schema``; ``quarter`` ("2026-Q4"); ``counting_rule``; ``generated_at``; ``data_as_of``;
    ``rows[{country_id, outlet_id, month, body_words, documents}]`` -- qualified stock only;
    ``outlets[{outlet_id, pending_documents, expected_additional_body_words, yield_body_words_per_fetched_document}]`` (the yield may
    be ``null``); ``runs_accounted[run_id]`` -- runs whose items are all in the stock or counted as pending.
    Optional (CPD-0068): ``countries[{country_id, local_basis: {documents, words}}]``, read into :attr:`Stock.local_basis`.
    Optional (CPD-0092): ``countries[{country_id, exact_copy_words}]`` and ``outlets[{processed_documents_in_quarter}]``.
    """
    _require(isinstance(doc, Mapping) and doc.get("schema") == STOCK_SCHEMA, f"not a {STOCK_SCHEMA}")
    for key in ("quarter", "counting_rule", "generated_at", "data_as_of", "rows", "outlets", "runs_accounted"):
        _require(key in doc, f"the stock lacks {key!r}")
    _require(isinstance(doc["quarter"], str) and bool(_QUARTER.match(doc["quarter"])), f"quarter: {doc['quarter']!r}")
    _require(isinstance(doc["counting_rule"], str) and bool(doc["counting_rule"]), "counting_rule is empty")
    generated = _instant(doc["generated_at"], "generated_at")
    _require(isinstance(doc["rows"], list) and isinstance(doc["outlets"], list) and isinstance(doc["runs_accounted"], list),
             "rows, outlets and runs_accounted are lists")
    words: dict[tuple[str, str, str], int] = {}
    for row in doc["rows"]:
        _require(all(key in row for key in ("country_id", "outlet_id", "month", "body_words", "documents")), f"incomplete row: {row}")
        _require(bool(_MONTH.match(str(row["month"]))), f"month: {row['month']!r}")
        key = (row["country_id"], row["outlet_id"], row["month"])
        _require(key not in words, f"two rows for {key}")
        _count(row["documents"], "documents")
        words[key] = _count(row["body_words"], "body_words")
    outlets: dict[str, OutletStock] = {}
    for row in doc["outlets"]:
        _require("outlet_id" in row and row["outlet_id"] not in outlets, f"outlet row without or with a repeated outlet_id: {row}")
        per = row.get("yield_body_words_per_fetched_document")
        _require(per is None or (isinstance(per, (int, float)) and not isinstance(per, bool) and 0 <= per < 20000), f"yield: {per!r}")
        outlets[row["outlet_id"]] = OutletStock(_count(row.get("pending_documents"), "pending_documents"),
                                                int(round(float(row.get("expected_additional_body_words", 0)))), None if per is None else float(per),
                                                _count(row.get("processed_documents_in_quarter", 0), "processed_documents_in_quarter"))
    local: dict[str, tuple[int, int]] = {}
    copies: dict[str, int] = {}
    for entry in doc.get("countries") or ():
        if isinstance(entry, Mapping) and "exact_copy_words" in entry:
            _require("country_id" in entry, f"countries[] without a country_id: {entry}")
            copies[entry["country_id"]] = _count(entry["exact_copy_words"], "exact_copy_words")
        stated = entry.get("local_basis") if isinstance(entry, Mapping) else None
        if stated is not None:                        # additive field: absent -> as before; present -> exactly {documents, words}
            _require(isinstance(stated, Mapping) and set(stated) == {"documents", "words"} and "country_id" in entry,
                     f"countries[].local_basis is {{documents, words}}: {entry}")
            local[entry["country_id"]] = (_count(stated["documents"], "local_basis.documents"), _count(stated["words"], "local_basis.words"))
    return Stock(doc["quarter"], generated, words, outlets, frozenset(str(r) for r in doc["runs_accounted"]), name, sha256, local, copies)


FRESH, STALE, MISSING, INVALID = "FRESH", "STALE", "MISSING", "INVALID"


def read_latest_stock(runtime: Path, quarter: str, *, now: datetime | None = None,
                      max_age: timedelta = STOCK_MAX_AGE) -> tuple[Stock | None, str, str]:
    """``(stock, status, detail)``: the newest valid stock of ``quarter``. ``FRESH``; ``STALE`` (valid but older than
    ``max_age`` -- returned, the caller decides); ``MISSING``; ``INVALID`` (there are files and none is a valid stock of the
    quarter). A newer file that is invalid is named in the detail."""
    now = now or datetime.now(timezone.utc)
    directory = stock_directory(runtime)
    files = sorted((p for p in directory.glob("*.json") if _STOCK_NAME.match(p.name)), reverse=True) if directory.is_dir() else []
    if not files:
        return None, MISSING, "no stock file"
    refused: list[str] = []
    for path in files[:5]:
        try:
            data = path.read_bytes()
            stock = validate_stock(json.loads(data.decode("utf-8")), name=path.name, sha256=sha256_bytes(data))
        except (OSError, ValueError) as error:
            refused.append(f"{path.name}: {str(error)[:160]}")
            continue
        if stock.quarter != quarter:
            refused.append(f"{path.name}: quarter {stock.quarter}, wanted {quarter}")
            continue
        if stock.generated_at > now + timedelta(minutes=10):
            refused.append(f"{path.name}: generated in the future")
            continue
        note = f"{path.name}" + (f"; refused newer: {refused}" if refused else "")
        return stock, (FRESH if now - stock.generated_at <= max_age else STALE), note
    return None, INVALID, "; ".join(refused)


__all__ = ["ExchangeError", "UNIT_SCHEMA", "STOCK_SCHEMA", "LOCAL_UNIT_SCHEMA", "LOCAL_UNITS_DIRECTORY", "LOCAL_UNIT_KEYS", "RAW_PRESERVED",
           "LOCAL_VERIFIED", "RAW_BASES", "LOCAL_VERIFICATION_METHOD", "local_units_directory", "local_unit_path", "validate_local_unit",
           "write_local_unit", "read_local_unit", "local_unit_files", "VERIFICATION_METHOD", "STOCK_MAX_AGE", "Stock", "OutletStock",
           "FRESH", "STALE", "MISSING", "INVALID", "units_directory", "unit_path", "validate_unit", "write_unit", "read_unit",
           "unit_files", "pack_mismatches", "stock_directory", "validate_stock", "read_latest_stock"]
