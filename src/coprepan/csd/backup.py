"""The daily controlled backup of a CSD store (activation decision D7): one verified copy a day into a dated directory of the
backup root, and a bounded number of verified copies kept.

    <root>/<YYYY-MM-DD>/store                  the copy, made by ``copying.copy_store`` (which verifies it in full)
    <root>/<YYYY-MM-DD>/BACKUP_VERIFIED.json   the durable proof, written only after that verification passed
    <root>/backup_log.jsonl                    one JSON line per run and per removal (append-only)

``copy_store`` itself leaves no durable proof outside the copy: its verdict is its return value (``ok``); the copy's own
``COPY_ID``/``EVIDENCE.jsonl``/``seals`` are written by ``verify`` on the copy whatever the outcome. So this module writes
``BACKUP_VERIFIED.json`` beside the copy (outside the copied store) only when ``copy_store`` returned ``ok``. A dated directory
without it -- an interrupted copy, a failed verification -- is never counted, never reused and never removed: it stays for a
person and is reported.

Retention (a count, never an age): after a run, the verified copies beyond the newest ``keep`` are removed -- never today's,
never anything while fewer than ``keep`` verified copies exist, never a directory whose name is not a date, which this module
did not record as verified, or which holds anything besides ``store`` and the record. A removal is a controlled deletion of a
directory this module created, receipted in ``backup_log.jsonl`` (what, bytes, why). This is the CSD store's backup copy, not a
preservation object: the source store is never touched apart from ``copy_store``'s writer lock.

The root must not lie inside the preservation BACKUP root (the directory carrying ``BACKUP_ROOT.json`` of
``primary_backup``): that root is a copy of PRESERVATION whose marker states that nothing in it is deleted by a tool, and its
verification lists everything beyond its baseline. Such a root is refused; the CSD copies need a BACKUP root of their own.
"""

from __future__ import annotations

import datetime as _dt
import json
import os
import re
import shutil
from pathlib import Path
from typing import Any

from .store import StoreError, utc_now

RECORD = "BACKUP_VERIFIED.json"
LOG = "backup_log.jsonl"
COPY_DIR = "store"
CREATED_BY = "csd_press backup"
KEEP_DEFAULT = 7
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


def _tree_bytes(path: Path) -> tuple[int, int]:
    files = nbytes = 0
    for p in path.rglob("*"):
        if p.is_file() and not p.is_symlink():
            files += 1
            nbytes += p.stat().st_size
    return files, nbytes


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
    """Every entry of the backup root: ``verified`` (dated, with this module's record), ``unverified`` (dated, without one: an
    interrupted copy or a failed verification, for a person), ``foreign`` (anything else, never touched). The log is not listed."""
    out: dict[str, list[str]] = {"verified": [], "unverified": [], "foreign": []}
    for p in sorted(Path(root).iterdir()):
        if p.name == LOG:
            continue
        if p.is_dir() and not p.is_symlink() and _is_date_name(p.name):
            out["verified" if read_record(p) else "unverified"].append(p.name)
        else:
            out["foreign"].append(p.name)
    return out


def prune(root: Path, *, keep: int, today: str) -> dict[str, Any]:
    """Remove the verified copies beyond the newest ``keep`` (by date name). Never today's, never while fewer than ``keep``
    verified copies exist, never a directory holding more than the copy and its record."""
    root = Path(root)
    if keep < 1:
        raise ValueError("keep must be at least 1")
    seen = classify(root)
    verified = sorted(seen["verified"], reverse=True)
    removed: list[dict[str, Any]] = []
    kept_back: list[dict[str, str]] = []
    if len(verified) > keep:
        for name in verified[keep:]:
            dated = root / name
            if name == today:                                    # cannot happen with a newest-first keep >= 1; stated anyway
                kept_back.append({"dir": name, "why": "today's copy is never removed"})
                continue
            extra = sorted(p.name for p in dated.iterdir() if p.name not in (COPY_DIR, RECORD))
            if extra or (dated / COPY_DIR).is_symlink():
                kept_back.append({"dir": name, "why": f"holds more than the copy and its record: {extra[:5]}"})
                continue
            files, nbytes = _tree_bytes(dated)
            receipt = {"event": "remove", "at": utc_now(), "dir": name, "files": files, "bytes": nbytes,
                       "why": f"verified copy beyond the newest {keep} verified copies (D7 retention); newest kept: "
                              f"{verified[:keep]}", "record": read_record(dated)}
            try:
                shutil.rmtree(dated)
            except OSError as error:
                receipt.update(outcome="REMOVE_FAILED", error=f"{type(error).__name__}: {error}"[:300])
            else:
                receipt["outcome"] = "REMOVED"
            _append_log(root, receipt)
            removed.append({k: receipt[k] for k in ("dir", "files", "bytes", "outcome")})
    return {"verified": verified, "unverified": seen["unverified"], "foreign": seen["foreign"], "keep": keep,
            "removed": removed, "kept_back": kept_back}


def run_backup(store: Path | str, root: Path | str, *, keep: int = KEEP_DEFAULT, today: str | None = None) -> dict[str, Any]:
    """One daily backup run. ``outcome``: ``COPIED`` (a new verified copy), ``ALREADY_VERIFIED`` (today's copy exists; no copy),
    ``VERIFY_FAILED`` (copied, not verified: no record, nothing pruned), ``COPY_FAILED`` (the copy raised; what it wrote stays,
    without a record), ``BLOCKED_LOCK`` (the store's writer lock is held:
    nothing copied), ``BLOCKED_UNVERIFIED_PRESENT`` (today's directory holds a copy without a record: left for a person)."""
    from . import copying

    if keep < 1:
        raise ValueError("keep must be at least 1")
    from ..primary_backup import MARKER as PRESERVATION_BACKUP_MARKER

    root = Path(root)
    if not root.parent.is_dir():
        raise StoreError(f"{root.parent}: the backup root's parent does not exist (an unreachable root is a refusal)")
    for place in (root, *root.parents):
        if (place / PRESERVATION_BACKUP_MARKER).is_file():
            raise StoreError(f"{root} lies inside the preservation BACKUP root {place} ({PRESERVATION_BACKUP_MARKER}: a copy of "
                             "PRESERVATION in which nothing is deleted by a tool, verified against its baseline): the CSD "
                             "copies, which this module prunes, need a root of their own")
    root.mkdir(exist_ok=True)
    today = today or _dt.datetime.now().astimezone().date().isoformat()
    if not _is_date_name(today):
        raise ValueError(f"{today!r} is not a date")
    dated = root / today
    result: dict[str, Any] = {"event": "backup", "at": utc_now(), "date": today, "store": str(store), "root": str(root)}

    def finish(outcome: str, *, do_prune: bool, **extra) -> dict[str, Any]:
        result.update(outcome=outcome, **extra)
        if do_prune:
            result["retention"] = prune(root, keep=keep, today=today)
        else:
            result["retention"] = {"skipped": f"nothing is pruned after {outcome}", **classify(root)}
        _append_log(root, {k: v for k, v in result.items() if k != "copy"} | {"copy_ok": (result.get("copy") or {}).get("ok")})
        return result

    if read_record(dated):
        return finish("ALREADY_VERIFIED", do_prune=True, record=read_record(dated))
    if dated.exists() and (not dated.is_dir() or any(dated.iterdir())):
        return finish("BLOCKED_UNVERIFIED_PRESENT", do_prune=False,
                      blocker=f"{dated} exists without a verification record (an interrupted copy or a failed verification): "
                              "left in place for a person; no further copy today")
    dated.mkdir(exist_ok=True)
    try:
        out = copying.copy_store(store, dated / COPY_DIR)
    except StoreError as error:
        if not any(dated.iterdir()):
            dated.rmdir()                                        # the empty directory this run just made
        if "another writer holds the store" in str(error):
            return finish("BLOCKED_LOCK", do_prune=False, blocker=str(error)[:300])
        return finish("COPY_FAILED", do_prune=False, blocker=f"{type(error).__name__}: {str(error)[:300]}")
    except OSError as error:                                     # an interrupted copy stays for a person (no record)
        if dated.exists() and not any(dated.iterdir()):
            dated.rmdir()
        return finish("COPY_FAILED", do_prune=False, blocker=f"{type(error).__name__}: {str(error)[:300]}")
    result["copy"] = out
    if not out.get("ok"):
        return finish("VERIFY_FAILED", do_prune=False,
                      blocker=f"the copy {dated / COPY_DIR} did not verify: no record, left in place for a person")
    record = {"created_by": CREATED_BY, "date": today, "at": utc_now(), "ok": True, "source": str(store),
              "copy": COPY_DIR, "copy_id": out.get("copy_id"), "files_copied": out.get("files_copied"),
              "bytes_copied": out.get("bytes_copied"), "verified": out.get("verified")}
    tmp = dated / (RECORD + ".tmp")
    with open(tmp, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps(record, indent=1, sort_keys=True) + "\n")
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(tmp, dated / RECORD)
    return finish("COPIED", do_prune=True, record=record)


EXIT_CODES = {"COPIED": 0, "ALREADY_VERIFIED": 0, "VERIFY_FAILED": 1, "COPY_FAILED": 1, "BLOCKED_LOCK": 3,
              "BLOCKED_UNVERIFIED_PRESENT": 3}

__all__ = ["run_backup", "prune", "classify", "read_record", "RECORD", "LOG", "COPY_DIR", "EXIT_CODES", "KEEP_DEFAULT"]
