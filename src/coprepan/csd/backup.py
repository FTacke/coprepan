"""The BACKUP root of the CSD store's protection copy: what lies there and where the daily backup stands.

    <root>/lasting/                  the one lasting copy, supplemented by ``lasting.run_backup`` (CPD-0089) with its
                                     ``BACKUP_VERIFIED.json``
    <root>/backup_log.jsonl          one JSON line per run (append-only)
    <root>/<YYYY-MM-DD>/             a dated full copy of the time before CPD-0089, if one still exists

No code makes, thins or removes a dated full copy any more (order of 30.12.2026). A dated directory that still exists is only
read: its record (``BACKUP_VERIFIED.json``) or start marker is shown, never changed. ``copy-store`` (``copying``) stays the
restore and relocation tool.

The root must not lie inside the preservation BACKUP root (the directory carrying ``BACKUP_ROOT.json`` of
``primary_backup``): that root is a copy of PRESERVATION whose marker states that nothing in it is deleted by a tool, and its
verification lists everything beyond its baseline. Such a root is refused; the CSD copies need a BACKUP root of their own.
"""

from __future__ import annotations

import datetime as _dt
import json
import re
from pathlib import Path
from typing import Any

from .store import Store, StoreError

RECORD = "BACKUP_VERIFIED.json"
STARTED = "BACKUP_STARTED.json"          # the start marker in a dated directory of the time before CPD-0089 (read only)
LOG = "backup_log.jsonl"
COPY_DIR = "store"
LASTING = "lasting"                      # the one supplemented copy (``lasting``, CPD-0089)
CREATED_BY = "csd_press backup"
STALE_HOURS_DEFAULT = 36                 # a newest verified copy older than this is an attention item (status, exit code)
VERIFY_BUDGET_SECONDS_DEFAULT = 5400     # time of the verification; the release/base/head states are done whatever it says (task limit 2 h 50)
RETRACTED = "BACKUP_VERIFY_FAILED.json"  # a record published during a run that then found a failure, set aside under this name
DATE_NAME = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def _is_date_name(name: str) -> bool:
    if not DATE_NAME.match(name):
        return False
    try:
        _dt.date.fromisoformat(name)
    except ValueError:
        return False
    return True


def _append_log(root: Path, record: dict[str, Any]) -> None:
    with open(root / LOG, "a", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps(record, sort_keys=True) + "\n")


def read_record(dated: Path) -> dict[str, Any] | None:
    """The verification record of a dated directory, if it is one this module wrote for a verified copy; else ``None``."""
    p = Path(dated) / RECORD
    if not p.is_file():
        return None
    try:
        rec = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(rec, dict) or rec.get("created_by") != CREATED_BY or rec.get("ok") is not True \
            or rec.get("date") != Path(dated).name or not (Path(dated) / COPY_DIR).is_dir():
        return None
    return rec


def classify(root: Path) -> dict[str, list[str]]:
    """The entries of the backup root beside the lasting copy: ``verified`` (dated, with a record), ``unverified`` (dated,
    without one: an interrupted copy or a failed verification), ``removing`` (what an unfinished removal left), ``foreign``
    (anything else). The log and the lasting copy are not listed. Read-only."""
    out: dict[str, list[str]] = {"verified": [], "unverified": [], "removing": [], "foreign": []}
    for p in sorted(Path(root).iterdir()):
        if p.name in (LOG, LASTING):
            continue
        if p.is_dir() and not p.is_symlink() and _is_date_name(p.name):
            out["verified" if read_record(p) else "unverified"].append(p.name)
        elif p.is_dir() and not p.is_symlink() and p.name.startswith(".removing-") and _is_date_name(p.name[len(".removing-"):]):
            out["removing"].append(p.name)
        else:
            out["foreign"].append(p.name)
    return out


def read_started(dated: Path) -> dict[str, Any] | None:
    """This module's own STARTED marker of a dated directory (``None`` when there is none or it is not ours)."""
    p = Path(dated) / STARTED
    if not p.is_file():
        return None
    try:
        rec = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(rec, dict) or rec.get("created_by") != CREATED_BY or rec.get("date") != Path(dated).name:
        return None
    return rec


def verified_names(root: Path) -> list[str]:
    """The verified copies, the one to rely on first: the lasting copy, then the dated ones, newest first."""
    root = Path(root)
    if not root.is_dir():
        return []
    return ([LASTING] if read_record(root / LASTING) else []) + sorted(classify(root)["verified"], reverse=True)


def newest_verified(root: Path) -> tuple[str, dict[str, Any]] | None:
    names = verified_names(root)
    return (names[0], read_record(Path(root) / names[0]) or {}) if names else None


def usable_root(root: Path) -> None:
    """Refuse a backup root that is unreachable or lies inside the preservation BACKUP root."""
    from ..primary_backup import MARKER as PRESERVATION_BACKUP_MARKER

    if not root.parent.is_dir():
        raise StoreError(f"{root.parent}: the backup root's parent does not exist (an unreachable root is a refusal)")
    for place in (root, *root.parents):
        if (place / PRESERVATION_BACKUP_MARKER).is_file():
            raise StoreError(f"{root} lies inside the preservation BACKUP root {place} ({PRESERVATION_BACKUP_MARKER}: a copy of "
                             "PRESERVATION verified against its baseline): the CSD copies need a root of their own")


def status(root: Path | str, *, now: _dt.datetime | None = None, stale_hours: float = STALE_HOURS_DEFAULT) -> dict[str, Any]:
    """Where the daily backup stands: the newest verified copy and its AGE (a copy older than ``stale_hours`` is an attention
    item), what the last run found missing, and the unverified dated directories. Local reads only."""
    now = now or _dt.datetime.now(_dt.timezone.utc)
    root = Path(root)
    seen = classify(root) if root.is_dir() else {"verified": [], "unverified": [], "removing": [], "foreign": []}
    newest = newest_verified(root) if root.is_dir() else None
    out: dict[str, Any] = {"root": str(root), "stale_hours": stale_hours, "unverified": seen["unverified"],
                           "newest_verified": None, "age_hours": None, "attention": []}
    if newest is None:
        out["attention"].append("NO_VERIFIED_COPY: the backup root holds no verified copy")
    else:
        at = newest[1].get("at")
        try:
            age = round((now - _dt.datetime.fromisoformat(str(at).replace("Z", "+00:00"))).total_seconds() / 3600, 2)
        except (TypeError, ValueError):
            age = None
        out.update(newest_verified=newest[0], newest_verified_at=at, age_hours=age,
                   verified_states=len(newest[1].get("verified") or {}), carried_states=len(newest[1].get("carried") or {}),
                           not_verified_states=len(newest[1].get("not_verified") or []))
        if not newest[1].get("verification_complete", True):
            complete = next((n for n in sorted(seen["verified"], reverse=True)
                             if (read_record(root / n) or {}).get("verification_complete", True)), None)
            out["attention"].append(f"VERIFICATION_INCOMPLETE: {out['not_verified_states']} state(s) of the {newest[0]} copy are not "
                                    f"verified (the next run carries on); newest complete copy: {complete}")
        if age is None or age > stale_hours:
            out["attention"].append(f"STALE_BACKUP: the newest verified copy ({newest[0]}) is {age} h old (limit {stale_hours} h)")
    if seen["unverified"]:
        out["attention"].append(f"UNVERIFIED_PRESENT: {seen['unverified']} (interrupted or failed copies, never counted)")
    last = _last_backup_event(root)
    if last.get("files_missing"):
        out["attention"].append(f"FILES_MISSING: {last.get('files_missing_count')} file(s), e.g. {last['files_missing'][0]}")
    out["stale"] = any(a.startswith(("STALE_BACKUP", "NO_VERIFIED_COPY")) for a in out["attention"])
    return out


def _last_backup_event(root: Path) -> dict[str, Any]:
    try:
        lines = (root / LOG).read_text(encoding="utf-8").splitlines()
    except OSError:
        return {}
    for line in reversed(lines):
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if event.get("event") == "backup":
            return event
    return {}


def _resume_problem(dated: Path, record: dict[str, Any]) -> str | None:
    """Why the verification of an existing copy cannot be continued (``None``: it can)."""
    try:
        copy = Store(dated / COPY_DIR)
        return copy.copy_binding_problem() or (None if copy.copy_id == record.get("copy_id") else "the record names another copy")
    except (StoreError, OSError, ValueError) as error:
        return f"{type(error).__name__}: {error}"


EXIT_CODES = {"SUPPLEMENTED": 0, "UNCHANGED": 0, "CONFLICT": 1, "SOURCE_DAMAGED": 1,
              "COPY_FAILED": 1, "VERIFY_FAILED": 1, "FILES_MISSING": 1, "BLOCKED_LOCK": 3}


def exit_code(out: dict[str, Any]) -> int:
    return EXIT_CODES.get(out.get("outcome"), 1)


__all__ = ["classify", "read_record", "read_started", "verified_names", "newest_verified", "status", "usable_root", "exit_code",
           "RECORD", "STARTED", "LOG", "COPY_DIR", "LASTING", "EXIT_CODES", "STALE_HOURS_DEFAULT"]
