"""Documents reserved for an independent qualification (CPD-0058). Pure but for reading the register.

A reservation is a rule fixed before its documents are fetched: a time window of the fetch and, per outlet stratum, a share of the
requested addresses chosen by their digest. While it is ``OPEN`` its documents are left out of scientific processing and of
development. It says nothing to acquisition or preservation. The register is ``config/validation/document_reservations.json``;
a missing or foreign file is a refusal, never "nothing is reserved".
"""

from __future__ import annotations

import hashlib
import json
from datetime import datetime
from pathlib import Path
from typing import Any, Mapping

SCHEMA = "coprepan-document-reservations/v1"
PATH = "config/validation/document_reservations.json"
OPEN, CLOSED = "OPEN", "CLOSED"
_REPOSITORY = Path(__file__).resolve().parents[2]


class ReservationError(ValueError):
    """The register is missing or not this schema."""


def _instant(text: str) -> datetime:
    value = datetime.fromisoformat(text.replace("Z", "+00:00"))
    if value.tzinfo is None:
        raise ReservationError(f"{PATH}: an instant must state its time zone: {text!r}")
    return value


def load(root: Path = _REPOSITORY) -> list[dict[str, Any]]:
    path = root / PATH
    if not path.is_file():
        raise ReservationError(f"{PATH}: missing -- the reservation register is required")
    data = json.loads(path.read_text(encoding="utf-8"))
    if data.get("schema") != SCHEMA or not isinstance(data.get("reservations"), list):
        raise ReservationError(f"{PATH}: not a {SCHEMA} register")
    for entry in data["reservations"]:
        if entry.get("status") not in (OPEN, CLOSED) or not entry.get("salt") or not entry.get("strata"):
            raise ReservationError(f"{PATH}: incomplete reservation {entry.get('reservation_id')!r}")
        _instant(entry["fetched_from"]), _instant(entry["fetched_before"])
    return data["reservations"]


def position(salt: str, address: str) -> float:
    """Where an address falls in ``[0, 1)`` under a salt."""
    return int.from_bytes(hashlib.sha256(f"{salt}\n{address}".encode("utf-8")).digest()[:8], "big") / 2 ** 64


def reserved(record: Mapping[str, Any], register: list[dict[str, Any]]) -> tuple[str, str] | None:
    """``(reservation_id, stratum)`` of an item fetch that an open reservation holds, or ``None``. An outlet's own stratum
    decides before the ``"*"`` stratum; an outlet with its own stratum is not drawn again by ``"*"``."""
    address = (record.get("request") or {}).get("requested_url")
    at = record.get("fetch_started_at")
    for entry in register:
        if entry["status"] != OPEN or at is None or address is None:
            continue
        if not _instant(entry["fetched_from"]) <= _instant(at) < _instant(entry["fetched_before"]):
            continue
        own = [s for s in entry["strata"] if s["outlets"] != "*" and record["outlet_id"] in s["outlets"]]
        for stratum in own or [s for s in entry["strata"] if s["outlets"] == "*"]:
            if position(entry["salt"], address) < stratum["share"]:
                return entry["reservation_id"], stratum["stratum"]
    return None


__all__ = ["load", "position", "reserved", "ReservationError", "SCHEMA", "PATH", "OPEN", "CLOSED"]
