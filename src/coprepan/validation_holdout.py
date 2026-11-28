"""The validation holdout's separation from development (CPD-0044, CPD-0046).

Acquisition runs made for an independent validation are listed in ``config/validation/holdout_runs.json``
(``coprepan-holdout-runs/v1``). Every development study iterates stored pages through ``scripts/study_content_quality.pages``,
which leaves these runs out unless it is told to include them -- only the gold tooling does, and only after the gold of their
package is frozen. A run is added to the register **before** anything reads its pages; it is never removed (a holdout once
seen by development is no longer one, and the register records the fact instead of hiding it).

**Protection by start time** (``protected_from``, CPD-0046): every acquisition run that *started* at or after this instant is
treated as a holdout run as well, listed or not. A run's id carries its start (``acq1-YYYYMMDDTHHMMSSffffffZ-...``), so the
runs of a holdout acquisition are invisible to development from their first request -- before anyone could list them. A run id
that does not carry a readable start is treated as protected while ``protected_from`` is set (the conservative reading).
"""

from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path

SCHEMA = "coprepan-holdout-runs/v1"
PATH = "config/validation/holdout_runs.json"
_REPOSITORY = Path(__file__).resolve().parents[2]
_RUN_START = re.compile(r"^acq\d+-(\d{8}T\d{6})(\d{0,6})Z-")


class HoldoutError(ValueError):
    """The register is missing or not this schema -- a refusal, never an empty register."""


def run_started(run_id: str) -> datetime | None:
    """The start instant a run id carries, or ``None``."""
    m = _RUN_START.match(run_id or "")
    if not m:
        return None
    base = datetime.strptime(m.group(1), "%Y%m%dT%H%M%S").replace(tzinfo=timezone.utc)
    return base.replace(microsecond=int((m.group(2) or "0").ljust(6, "0")))


class HoldoutRuns(frozenset):
    """The listed holdout runs; ``in`` also answers true for every run that started at or after ``protected_from``."""

    protected_from: datetime | None = None

    def __contains__(self, run_id: object) -> bool:      # noqa: D105
        if frozenset.__contains__(self, run_id):
            return True
        if self.protected_from is None or not isinstance(run_id, str):
            return False
        started = run_started(run_id)
        return started is None or started >= self.protected_from


def _instant(text: str) -> datetime:
    value = datetime.fromisoformat(text.replace("Z", "+00:00"))
    if value.tzinfo is None:
        raise HoldoutError(f"{PATH}: protected_from must state its time zone")
    return value.astimezone(timezone.utc)


def holdout_runs(root: Path = _REPOSITORY) -> HoldoutRuns:
    """The run ids of the validation holdout (an empty register is a valid answer; a missing or foreign file is not)."""
    path = root / PATH
    if not path.is_file():
        raise HoldoutError(f"{PATH}: missing -- the holdout register is required")
    data = json.loads(path.read_text(encoding="utf-8"))
    if data.get("schema") != SCHEMA or not isinstance(data.get("runs"), list):
        raise HoldoutError(f"{PATH}: not a {SCHEMA} register")
    out = HoldoutRuns(r["run_id"] for r in data["runs"])
    if data.get("protected_from"):
        out.protected_from = _instant(data["protected_from"])
    return out


__all__ = ["holdout_runs", "run_started", "HoldoutRuns", "HoldoutError", "SCHEMA", "PATH"]
