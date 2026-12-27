"""Bounded fixity rotation of the CSD protection copies, and their small status file (2026-12-22, audit finding CSD-3).

The two protection copies of a release -- BACKUP (``<backup root>/<date>/store``, on D:) and PRESERVATION (``<to root>/<date>/store``,
the share) -- were verified once, when they were made, and never read again. Silent damage of an object on either would stay
unseen until the day the copy is needed. This module gives each copy a small, bounded, regular re-read, **through verify's own
mechanism**: ``verify.verify_state(full=False)`` on one release-tier state of the copy. That re-hashes 1/B of the state's objects
on every run (the rotation; any object whose evidence is older than 90 days, or whose size or mtime changed, too), appends the
fixity evidence to the copy's own hash-chained ``EVIDENCE.jsonl`` and renews the state's seal. Nothing here invents a second kind
of evidence.

Rules.
* One release state per copy and run (the one whose last rotation is the oldest), never all: the rotation bucket follows the
  copy's run counter, and alternating between states with a power-of-two bucket count would let a state see the same buckets
  for ever. The bucket count is 17 (prime) for that reason: every object of a state is re-hashed within 17 runs of that state.
* Bounded by a time budget (default 5 min per copy), checked between objects; the evidence of the objects done is kept and the
  next run goes on. The structural part of a verification (catalogues, referential pass) is not interruptible and does not
  count against the budget, so that every run that reads the copy also re-reads objects.
* A copy that does not answer is a **recorded skip**, never a failure of the release or of the run that called this: the share
  is touched only when the caller has just reached it, and every error is caught and recorded. A damaged object is the one
  finding that is not a skip: result ``FAIL``, with the object named.
* A copy whose identity binding is broken (carried over, renamed) is NOT rotated: ``verify_state`` would give it a new identity
  and read everything. It is recorded as ``SKIPPED`` with the reason, for a person.

``protection_status.json`` (in the BACKUP root; written atomically, local) says, per copy: where it is, its copy id, when it was
last verified in full (the record written when it was made), when it was last rotated, the oldest fixity evidence its release
state relied on, and the result. It never says more than was checked.
"""

from __future__ import annotations

import datetime as _dt
import json
import os
import time
from pathlib import Path
from typing import Any, Callable, Mapping

from .store import Store, utc_now

STATUS = "protection_status.json"
SCHEMA = "coprepan-csd-protection-status/1"
BUCKETS = 17                              # prime: see the module note
BUDGET_SECONDS_DEFAULT = 300.0            # per copy, per run: a bounded re-reading, never the whole copy
ROTATION_STALE_DAYS = 14                  # a copy not rotated for this long is an attention item (a skipped share, a broken task)
RESULTS = ("PASS", "FAIL", "INCOMPLETE", "SKIPPED", "ERROR")


def _write_json_atomic(path: Path, value: Any) -> None:
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(value, indent=1, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    os.replace(tmp, path)


def read_status(backup_root: Path | str) -> dict[str, Any]:
    try:
        doc = json.loads((Path(backup_root) / STATUS).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return doc if isinstance(doc, dict) else {}


def _deadline_stop(budget_seconds: float | None, clock: Callable[[], float] = time.monotonic) -> Callable[[], str | None]:
    """The budget bounds the re-reading: its clock starts when it is first asked, before the first object. Loading the state
    comes earlier and cannot be interrupted; on the share it took longer than the whole budget (2026-12-24: 36 minutes, then
    stopped with no object done, as it would have every day)."""
    deadline: float | None = None

    def stop() -> str | None:
        nonlocal deadline
        if not budget_seconds:
            return None
        if deadline is None:
            deadline = clock() + budget_seconds
        if clock() > deadline:
            return f"the fixity rotation's time budget ({budget_seconds:g} s) is spent"
        return None

    return stop


def rotate_copy(copy_dir: Path | str, *, budget_seconds: float | None = BUDGET_SECONDS_DEFAULT,
                last_rotation: Mapping[str, str] | None = None, buckets: int = BUCKETS,
                stop: Callable[[], str | None] | None = None) -> dict[str, Any]:
    """One bounded rotation of one protection copy: ``verify_state(full=False)`` of its release state rotated longest ago.

    ``last_rotation``: ``state -> utc`` of earlier rotations (from the status file) -- the state not yet rotated, or rotated
    longest ago, is taken. Returns ``result`` (``PASS`` / ``FAIL`` / ``INCOMPLETE`` / ``SKIPPED`` / ``ERROR``), the state, the
    copy id, ``oldest_evidence_utc`` (the oldest fixity evidence the verification relied on; ``None``: every object was hashed
    now), the objects checked/reused/rotated/failed and the seconds. Never raises for a copy that cannot be read: that is
    ``ERROR`` or ``SKIPPED`` with the reason."""
    from . import copying, verify

    started = time.perf_counter()
    out: dict[str, Any] = {"copy_dir": str(copy_dir), "at": utc_now()}

    def done(result: str, **extra: Any) -> dict[str, Any]:
        out.update(result=result, seconds=round(time.perf_counter() - started, 3), **extra)
        return out

    try:
        store = Store(copy_dir)
        if store.copy_id is None:
            return done("SKIPPED", reason="the copy has no identity (it was never verified): nothing to rotate")
        out["copy_id"] = store.copy_id
        bound = store.copy_binding_problem()
        if bound:
            return done("SKIPPED", reason=f"the copy's identity binding is broken ({bound}); a rotation would read everything under a "
                                          "new identity: left for a person")
        states = [s for s, tier in copying.verification_order(store) if tier == "release"]
        if not states:
            return done("SKIPPED", reason="the copy holds no release-tier state")
        last = dict(last_rotation or {})
        state = min(states, key=lambda s: (last.get(s) or "", s))
        out["state"] = state
        res = verify.verify_state(store, state, full=False, buckets=buckets,
                                  stop=stop if stop is not None else _deadline_stop(budget_seconds))
    except OSError as error:                      # the share went away, a file is locked: a skip, never a verdict about the copy
        return done("SKIPPED", reason=f"{type(error).__name__}: {str(error)[:250]} (the copy could not be read now)")
    except Exception as error:  # noqa: BLE001 -- a rotation must never break the run that called it
        return done("ERROR", reason=f"{type(error).__name__}: {str(error)[:250]}")
    fixity = res.get("fixity") or {}
    outcome = res.get("outcome")
    result = "PASS" if res.get("ok") else ("INCOMPLETE" if outcome == verify.INCOMPLETE else "FAIL")
    return done(result, outcome=outcome, objects=fixity.get("objects"), checked=fixity.get("checked"), reused=fixity.get("reused"),
                rotated=fixity.get("rotated"), failed=fixity.get("failed"), bytes_read=fixity.get("bytes_read"),
                oldest_evidence_utc=fixity.get("oldest_evidence_utc"),
                **({"problems": ((fixity.get("problems") or []) + ((res.get("content") or {}).get("problems") or []) +
                                 ((res.get("release") or {}).get("problems") or []))[:10]} if result == "FAIL" else {}),
                **({"stopped": res.get("stopped")} if res.get("stopped") else {}))


def _copy_entry(role: str, copy_dir: Path | None, record: Mapping[str, Any] | None, previous: Mapping[str, Any], rotation: dict[str, Any] | None,
                skipped: str | None) -> dict[str, Any]:
    """The status entry of one copy after this run: what is known stays, what this run found replaces it."""
    entry = dict(previous)
    entry.update(role=role, path=str(copy_dir) if copy_dir else previous.get("path"))
    if record:
        complete = record.get("verification_complete", True)
        entry.update(copy_id=record.get("copy_id") or entry.get("copy_id"), date=record.get("date") or entry.get("date"),
                     # a record with carried states (CPD-0079): the oldest full verification any of its claims rests on
                     last_full_verification_utc=(record.get("oldest_verification_utc") if record.get("carried") else record.get("at"))
                     if complete else None, last_verification_utc=record.get("at"),
                     verification_complete=complete)
    rotations = dict(entry.get("last_rotation_by_state") or {})
    if rotation is not None and rotation.get("result") not in ("SKIPPED", "ERROR"):
        if rotation.get("state") and rotation["result"] in ("PASS", "FAIL"):
            rotations[rotation["state"]] = rotation["at"]
        entry.update(last_rotation_utc=rotation["at"], result=rotation["result"], state=rotation.get("state"),
                     oldest_object_evidence_utc=rotation.get("oldest_evidence_utc") or (rotation["at"] if rotation["result"] == "PASS" else None),
                     objects=rotation.get("objects"), rotated=rotation.get("rotated"), checked=rotation.get("checked"),
                     seconds=rotation.get("seconds"), problems=rotation.get("problems"), skip=None)
        if rotation["result"] == "PASS":
            entry["last_pass_utc"] = rotation["at"]
        elif rotation["result"] == "FAIL":
            entry["damaged"] = {"at": rotation["at"], "state": rotation.get("state")}     # stays for this copy id: a later PASS of
                                                                                          # another state does not clear it
    elif rotation is not None:                      # skipped or error: recorded, the earlier findings stay as they were
        entry.update(skip={"at": rotation["at"], "result": rotation["result"], "reason": rotation.get("reason")},
                     last_attempt_result=rotation["result"])
    elif skipped:
        entry.update(skip={"at": utc_now(), "result": "SKIPPED", "reason": skipped}, last_attempt_result="SKIPPED")
    entry["last_rotation_by_state"] = rotations
    return entry


def run(backup_root: Path | str, *, to_root: Path | str | None = None, share_answered: bool = False, share_note: str | None = None,
        budget_seconds: float | None = BUDGET_SECONDS_DEFAULT, preserved_date: str | None = None,
        now: _dt.datetime | None = None) -> dict[str, Any]:
    """Rotate the newest verified BACKUP copy and, when the caller has just reached the share (``share_answered``), the preserved
    copy of ``preserved_date``; update ``protection_status.json``. Returns a compact summary (no object lists): it goes into the
    run's log line. Local I/O failures of the status file are tolerated (D: is the BACKUP copy's own disk)."""
    from . import backup as B

    backup_root = Path(backup_root)
    status = read_status(backup_root)
    copies = dict(status.get("copies") or {})
    summary: dict[str, Any] = {"budget_seconds_per_copy": budget_seconds, "buckets": BUCKETS}
    attention: list[str] = []

    found = B.newest_verified(backup_root)
    if found is None:
        summary["BACKUP"] = {"result": "SKIPPED", "reason": "no verified BACKUP copy"}
    else:
        date, rec = found
        copy_dir = backup_root / date / B.COPY_DIR
        previous = copies.get("BACKUP") or {}
        rot = rotate_copy(copy_dir, budget_seconds=budget_seconds,
                          last_rotation=previous.get("last_rotation_by_state") if previous.get("copy_id") == rec.get("copy_id") else None)
        copies["BACKUP"] = _copy_entry("BACKUP", copy_dir, {**rec, "date": date}, previous if previous.get("copy_id") == rec.get("copy_id") else {}, rot, None)
        summary["BACKUP"] = {k: rot.get(k) for k in ("result", "state", "reason", "objects", "rotated", "oldest_evidence_utc", "seconds", "problems") if rot.get(k) is not None}

    previous = copies.get("PRESERVATION") or {}
    if to_root is not None and preserved_date and share_answered:
        from . import preserve as P

        copy_root = Path(to_root) / preserved_date
        try:
            rec = P.read_record(copy_root) or {}
        except OSError:
            rec = {}
        same = bool(previous.get("copy_id")) and previous.get("copy_id") == rec.get("copy_id")
        rot = rotate_copy(copy_root / B.COPY_DIR, budget_seconds=budget_seconds,
                          last_rotation=previous.get("last_rotation_by_state") if same else None)
        copies["PRESERVATION"] = _copy_entry("PRESERVATION", copy_root / B.COPY_DIR, {**rec, "date": preserved_date},
                                             previous if same else {}, rot, None)
        summary["PRESERVATION"] = {k: rot.get(k) for k in ("result", "state", "reason", "objects", "rotated", "oldest_evidence_utc", "seconds", "problems") if rot.get(k) is not None}
    elif to_root is not None:
        why = share_note or "the share was not reached by this run: not touched"
        copies["PRESERVATION"] = _copy_entry("PRESERVATION", None, None, previous, None, why)
        summary["PRESERVATION"] = {"result": "SKIPPED", "reason": why}

    for role, entry in copies.items():
        if entry.get("result") == "FAIL":
            attention.append(f"PROTECTION_COPY_DAMAGED: the {role} copy failed its fixity rotation ({(entry.get('problems') or ['no detail'])[0]})")
        last = _instant(entry.get("last_rotation_utc"))
        if last is not None and ((now or _dt.datetime.now(_dt.timezone.utc)) - last).total_seconds() > ROTATION_STALE_DAYS * 86400:
            attention.append(f"ROTATION_STALE: the {role} copy has not been rotated since {entry.get('last_rotation_utc')} "
                             f"(limit {ROTATION_STALE_DAYS} days)")
    doc = {"schema": SCHEMA, "updated_utc": utc_now(), "copies": copies, "attention": attention,
           "note": "fixity rotation of the protection copies through verify's own evidence; a skipped copy keeps its earlier findings "
                   "and the reason of the skip"}
    try:
        _write_json_atomic(backup_root / STATUS, doc)
    except OSError as error:
        summary["status_file"] = f"not written: {type(error).__name__}"
    summary["attention"] = attention
    summary["failed"] = any(isinstance(summary.get(r), dict) and summary[r].get("result") == "FAIL" for r in ("BACKUP", "PRESERVATION"))
    return summary


def _instant(text: Any) -> _dt.datetime | None:
    if not text:
        return None
    try:
        return _dt.datetime.fromisoformat(str(text).replace("Z", "+00:00"))
    except ValueError:
        return None


__all__ = ["rotate_copy", "run", "read_status", "STATUS", "SCHEMA", "BUCKETS", "BUDGET_SECONDS_DEFAULT", "ROTATION_STALE_DAYS"]
