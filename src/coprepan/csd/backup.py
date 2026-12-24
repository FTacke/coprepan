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
STARTED = "BACKUP_STARTED.json"          # 2026-12-22: written into the dated directory BEFORE the copy; names the process
LOG = "backup_log.jsonl"
COPY_DIR = "store"
CREATED_BY = "csd_press backup"
KEEP_DEFAULT = 7
STALE_HOURS_DEFAULT = 36                 # a newest verified copy older than this is an attention item (status, exit code)
VERIFY_BUDGET_SECONDS_DEFAULT = 5400     # time for the ``other`` tier of states after the release/base/head states (task limit 2 h 50)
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


def _write_marker(dated: Path, rec: dict[str, Any]) -> None:
    tmp = dated / (STARTED + ".tmp")
    with open(tmp, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps(rec, indent=1, sort_keys=True) + "\n")
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(tmp, dated / STARTED)


def _end_marker(dated: Path, outcome: str) -> None:
    """The run ended on its own terms (whatever the outcome): the marker says so, which keeps the directory for a person."""
    rec = read_started(dated)
    if rec is not None:
        _write_marker(dated, {**rec, "ended": {"at": utc_now(), "outcome": outcome}})


def clear_interrupted(root: Path) -> dict[str, Any]:
    """Remove the unverified dated directories that this module PROVABLY created and abandoned (2026-12-22): its STARTED marker
    is there and names a process (host, pid, start time) that no longer exists, the marker records no end (the run was killed,
    not finished or failed -- a failed verification stays for a person), the directory holds nothing but ``store`` and the
    marker, and a verified copy exists. Everything else -- no marker, a live owner, other content -- is only reported. Each
    removal is receipted in the log like a retention removal."""
    from .lock_recovery import judge, this_host

    root = Path(root)
    seen = classify(root)
    removed: list[dict[str, Any]] = []
    kept: list[dict[str, str]] = []
    for name in seen["unverified"]:
        dated = root / name
        marker = read_started(dated)
        if marker is None:
            kept.append({"dir": name, "why": "no STARTED marker of this module: not provably its own interrupted copy; for a person"})
            continue
        if marker.get("ended"):
            kept.append({"dir": name, "why": f"the run ended with {marker['ended'].get('outcome')}: for a person"})
            continue
        orphaned, why_dead = judge(marker, host=this_host())
        if not orphaned:
            kept.append({"dir": name, "why": f"the owner is not provably dead: {why_dead}"})
            continue
        if not seen["verified"]:
            kept.append({"dir": name, "why": "no verified copy exists: nothing is removed while it could be the only copy"})
            continue
        extra = sorted(p.name for p in dated.iterdir() if p.name not in (COPY_DIR, STARTED))
        if extra or (dated / COPY_DIR).is_symlink():
            kept.append({"dir": name, "why": f"holds more than the copy and the marker: {extra[:5]}"})
            continue
        files, nbytes = _tree_bytes(dated)
        receipt = {"event": "remove", "at": utc_now(), "dir": name, "files": files, "bytes": nbytes,
                   "why": f"interrupted copy of this module (BACKUP_STARTED.json: pid {marker.get('pid')}, started "
                          f"{marker.get('at')}; {why_dead}; no end recorded); verified copies exist: {sorted(seen['verified'])[-3:]}",
                   "started": marker}
        try:
            shutil.rmtree(dated)
        except OSError as error:
            receipt.update(outcome="REMOVE_FAILED", error=f"{type(error).__name__}: {error}"[:300])
        else:
            receipt["outcome"] = "REMOVED"
        _append_log(root, receipt)
        removed.append({k: receipt[k] for k in ("dir", "files", "bytes", "outcome")})
    return {"removed": removed, "kept": kept}


def newest_verified(root: Path) -> tuple[str, dict[str, Any]] | None:
    root = Path(root)
    names = sorted(classify(root)["verified"]) if root.is_dir() else []
    return (names[-1], read_record(root / names[-1]) or {}) if names else None


def status(root: Path | str, *, now: _dt.datetime | None = None, stale_hours: float = STALE_HOURS_DEFAULT) -> dict[str, Any]:
    """Where the daily backup stands: the newest verified copy and its AGE (a copy older than ``stale_hours`` is an attention
    item), the unverified directories and which of them this module could clear. Local reads only."""
    now = now or _dt.datetime.now(_dt.timezone.utc)
    root = Path(root)
    seen = classify(root) if root.is_dir() else {"verified": [], "unverified": [], "foreign": []}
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
                   verified_states=len(newest[1].get("verified") or {}), not_verified_states=len(newest[1].get("not_verified") or []))
        if age is None or age > stale_hours:
            out["attention"].append(f"STALE_BACKUP: the newest verified copy ({newest[0]}) is {age} h old (limit {stale_hours} h)")
    if seen["unverified"]:
        out["attention"].append(f"UNVERIFIED_PRESENT: {seen['unverified']} (interrupted or failed copies, never counted)")
    out["stale"] = any(a.startswith(("STALE_BACKUP", "NO_VERIFIED_COPY")) for a in out["attention"])
    return out


def _unfinished_preservation(root: Path) -> str | None:
    """The date whose transfer to PRESERVATION is pending, from the preserve step's own local state (``preserve_state.json``)."""
    try:
        job = json.loads((Path(root) / "preserve_state.json").read_text(encoding="utf-8")).get("pending")
        return str(job["date"]) if isinstance(job, dict) and job.get("date") else None
    except (OSError, ValueError, AttributeError):
        return None


def prune(root: Path, *, keep: int, today: str) -> dict[str, Any]:
    """Remove the verified copies beyond the newest ``keep`` (by date name). Never today's, never while fewer than ``keep``
    verified copies exist, never a directory holding more than the copy and its record, never the newest copy in which EVERY
    state was verified (2026-12-22: copies whose time budget left states out must not push the last complete one out)."""
    root = Path(root)
    if keep < 1:
        raise ValueError("keep must be at least 1")
    seen = classify(root)
    verified = sorted(seen["verified"], reverse=True)
    removed: list[dict[str, Any]] = []
    kept_back: list[dict[str, str]] = []
    # a record from before the field existed is of a copy whose every state was verified (that was the only way to a record)
    complete = next((n for n in verified if (read_record(root / n) or {}).get("verification_complete", True)), None)
    if len(verified) > keep:
        for name in verified[keep:]:
            if name == complete:
                kept_back.append({"dir": name, "why": "the newest copy in which every state was verified"})
                continue
            dated = root / name
            if name == _unfinished_preservation(root):
                kept_back.append({"dir": name, "why": "the source of an unfinished preservation: kept until it is finished (CPD-0070)"})
                continue
            if name == today:                                    # cannot happen with a newest-first keep >= 1; stated anyway
                kept_back.append({"dir": name, "why": "today's copy is never removed"})
                continue
            extra = sorted(p.name for p in dated.iterdir() if p.name not in (COPY_DIR, RECORD, STARTED))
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


def run_backup(store: Path | str, root: Path | str, *, keep: int = KEEP_DEFAULT, today: str | None = None,
               verify_budget_seconds: float | None = VERIFY_BUDGET_SECONDS_DEFAULT) -> dict[str, Any]:
    """One daily backup run. ``outcome``: ``COPIED`` (a new verified copy), ``ALREADY_VERIFIED`` (today's copy exists; no copy),
    ``VERIFY_FAILED`` (copied, not verified: no record, nothing pruned), ``COPY_FAILED`` (the copy raised; what it wrote stays,
    without a record), ``BLOCKED_LOCK`` (the store's writer lock is held:
    nothing copied), ``BLOCKED_UNVERIFIED_PRESENT`` (today's directory holds a copy without a record: left for a person).

    The run first writes a STARTED record (pid, host, process start) into the log and a marker into the dated directory; a later
    run clears an unverified directory only if that marker proves this module made it and died there (:func:`clear_interrupted`).
    ``verify_budget_seconds`` bounds the time for the states beyond the release, base and head states (``copying.copy_store``);
    the record names the states verified and the states not verified."""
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
    cleanup = clear_interrupted(root)                            # only what this module provably made and abandoned
    if cleanup["removed"] or cleanup["kept"]:
        result["interrupted_copies"] = cleanup
    if dated.exists() and (not dated.is_dir() or any(dated.iterdir())):
        return finish("BLOCKED_UNVERIFIED_PRESENT", do_prune=False,
                      blocker=f"{dated} exists without a verification record (an interrupted copy or a failed verification): "
                              "left in place for a person; no further copy today")
    from .lock_recovery import own_lock_fields

    dated.mkdir(exist_ok=True)
    started = {"created_by": CREATED_BY, "date": today, "at": utc_now(), "store": str(store), **own_lock_fields()}
    _write_marker(dated, started)                                # a killed run leaves this: its owner can be proven dead
    _append_log(root, {"event": "backup_started", **started})

    def discard_marker_only() -> None:
        if dated.exists() and sorted(p.name for p in dated.iterdir()) == [STARTED]:
            (dated / STARTED).unlink()
            dated.rmdir()                                        # the directory this run just made, nothing copied

    try:
        out = copying.copy_store(store, dated / COPY_DIR, verify_budget_seconds=verify_budget_seconds)
    except StoreError as error:
        discard_marker_only()
        if dated.exists():
            _end_marker(dated, "COPY_FAILED")
        if "another writer holds the store" in str(error):
            return finish("BLOCKED_LOCK", do_prune=False, blocker=str(error)[:300])
        return finish("COPY_FAILED", do_prune=False, blocker=f"{type(error).__name__}: {str(error)[:300]}")
    except OSError as error:                                     # an interrupted copy stays for a person (no record)
        discard_marker_only()
        if dated.exists():
            _end_marker(dated, "COPY_FAILED")
        return finish("COPY_FAILED", do_prune=False, blocker=f"{type(error).__name__}: {str(error)[:300]}")
    result["copy"] = out
    if not out.get("ok"):
        _end_marker(dated, "VERIFY_FAILED")
        return finish("VERIFY_FAILED", do_prune=False,
                      blocker=f"the copy {dated / COPY_DIR} did not verify: no record, left in place for a person")
    complete = bool(out.get("complete"))
    record = {"created_by": CREATED_BY, "date": today, "at": utc_now(), "ok": True, "source": str(store),
              "copy": COPY_DIR, "copy_id": out.get("copy_id"), "files_copied": out.get("files_copied"),
              "bytes_copied": out.get("bytes_copied"), "verified": out.get("verified"),
              "not_verified": out.get("not_verified") or [], "verification_complete": complete,
              "verification_scope": ("every frozen state of the copy" if complete else
                                     f"{len(out.get('verified') or {})} states (release-pinned, base and head states first); "
                                     f"{len(out.get('not_verified') or [])} states NOT verified (listed): only the verified states "
                                     "and the objects they reference are claimed"),
              "verification": out.get("verification")}
    tmp = dated / (RECORD + ".tmp")
    with open(tmp, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps(record, indent=1, sort_keys=True) + "\n")
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(tmp, dated / RECORD)
    _end_marker(dated, "COPIED")
    return finish("COPIED", do_prune=True, record=record)


EXIT_CODES = {"COPIED": 0, "ALREADY_VERIFIED": 0, "VERIFY_FAILED": 1, "COPY_FAILED": 1, "BLOCKED_LOCK": 3,
              "BLOCKED_UNVERIFIED_PRESENT": 3}

__all__ = ["run_backup", "prune", "classify", "read_record", "read_started", "clear_interrupted", "newest_verified", "status",
           "RECORD", "STARTED", "LOG", "COPY_DIR", "EXIT_CODES", "KEEP_DEFAULT", "STALE_HOURS_DEFAULT"]
