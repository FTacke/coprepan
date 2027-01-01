"""What the PRESERVATION side of the CSD protection copies shares: the hold on the share, the lock, the verification of a copy on
the share, the local state (the pending protection job) and its status (operator decision of 2026-12-17, both corpora).

The order of creation and transfer is: the protection copy is built ONCE, locally on D: (``lasting.run_backup``, which verifies it
and records ``BACKUP_VERIFIED.json``); then ``lasting.run_preserve`` supplements the copy on PRESERVATION from THAT verified copy,
never from the working store.

    <backup root>/lasting/                  the lasting copy on D: (CPD-0089)
    <backup root>/preserve_state.json       the pending protection job and the last preserved copy (local; no share needed)
    <backup root>/preserve_log.jsonl        every run of the preservation step, deferrals included (append-only, local)
    <to root>/lasting/                      the lasting copy on PRESERVATION, with PRESERVE_VERIFIED.json
    <to root>/preserve_log.jsonl            what touched the share (append-only)

Dated full copies are no longer made, transferred or thinned by any code (CPD-0089, order of 30.12.2026). Dated directories that
still exist are only read: their records are shown by :func:`status` and nothing here writes or removes them.

Protection state (stated, never implied). A verified BACKUP copy that is not yet preserved is a PENDING PROTECTION JOB: it is on
D: only. The state file and ``status`` say so; a backlog older than the limit (default: ``pending.max_age_hours`` of
``config/resource_policy.json``, 72 h) is a warning.

When it runs. ``hold`` (see :func:`share_hold`) is consulted before the share is touched and between files during the transfer:
the share-protection window (default Monday-Friday 08:00-11:30, Europe/Berlin), the policy's calendar and quiet windows, the
operator's pause file, CO.RA.PAN's observation of the share (degraded, slow, recovering) and the share gate's back-off.
"""

from __future__ import annotations

import datetime as _dt
import json
import os
import time
from pathlib import Path
from typing import Any, Callable, Mapping

from . import backup as B
from . import protection
from .store import Store, StoreError, utc_now

RECORD = "PRESERVE_VERIFIED.json"
FAILED_RECORD = "PRESERVE_VERIFY_FAILED.json"   # the lasting copy failed a verification: its record under another name
LOG = "preserve_log.jsonl"
STATE = "preserve_state.json"
LOCK = ".preserve.lock"
COPY_DIR = B.COPY_DIR
CREATED_BY = "csd_press preserve"
BACKLOG_HOURS_DEFAULT = 72                      # config/resource_policy.json pending.max_age_hours (CPD-0033), the CLI's default
SOURCE_SEAL_MAX_AGE_DAYS = 30                   # a seal's age is not the BACKUP copy's integrity (sizes, mtimes and ids are checked)
POLL_SECONDS = 5.0                              # how often the hold is re-read during a transfer (between files)
POLICY = "coprepan-csd-preservation/2"          # CPD-0070: the levels a preserved copy is verified to
LEDGER = "FILE_FIXITY.jsonl"                    # beside the copy: the files whose bytes were already read on PRESERVATION
OUTCOMES_OK = ("PRESERVED", "ALREADY_PRESERVED")
EXIT_CODES = {"PRESERVED": 0, "ALREADY_PRESERVED": 0,
              "NO_VERIFIED_BACKUP": 3, "SOURCE_NOT_INTACT": 1,
              "SCHEDULED_PAUSE": 3, "DEFERRED_RESOURCE_PRIORITY": 3, "DEFERRED_SHARE_UNAVAILABLE": 3,
              "STOPPED_HELD": 3, "STOPPED_TIME_BUDGET": 3,
              "SHARE_UNAVAILABLE": 3, "REFUSED": 3, "BLOCKED_ACTIVE": 3, "BLOCKED_LOCK": 3,
              "VERIFY_FAILED": 1, "COPY_FAILED": 1}


def backups_newest(backup_root: Path | str, *, stale_hours: float = B.STALE_HOURS_DEFAULT,
                   now: _dt.datetime | None = None) -> dict[str, Any]:
    """The newest verified BACKUP copy, its age in hours and whether it is stale (older than ``stale_hours`` or none exists)."""
    now = now or _now()
    found = verified_backups(Path(backup_root))
    if not found:
        return {"date": None, "verified_at": None, "age_hours": None, "stale": True, "stale_hours": stale_hours,
                "attention": "NO_VERIFIED_BACKUP: no verified BACKUP copy exists"}
    date, rec = found[0]
    at = _instant(rec.get("at"))
    age = _hours(at, now) if at else None
    stale = age is None or age > stale_hours
    return {"date": date, "verified_at": rec.get("at"), "age_hours": age, "stale": stale, "stale_hours": stale_hours,
            "attention": (f"STALE_BACKUP: the newest verified BACKUP copy ({date}) is {age} h old (limit {stale_hours} h): the daily "
                          "backup has not produced a verified copy since; ALREADY_PRESERVED only means that copy is preserved") if stale else None}


def exit_code(out: dict[str, Any]) -> int:
    """The exit code of one run: the outcome's own, except that an OK outcome with a stale newest BACKUP copy is 3 (attention)."""
    code = EXIT_CODES.get(out.get("outcome"), 1)
    if (out.get("protection_rotation") or {}).get("failed"):
        return 1                                        # a protection copy failed its fixity rotation: damaged bytes (CSD-3)
    if code == 0 and (out.get("newest_verified_backup") or {}).get("stale"):
        return 3
    return code


def _rotate_copies(backup_root: Path, to_root: Path, outcome: str, result: dict[str, Any], share_reached: bool,
                   budget: float) -> dict[str, Any]:
    """The bounded fixity rotation after a run (:mod:`protection`). The share copy is rotated only when this run reached the
    share and its newest copy is preserved and verified there; otherwise the skip and its reason are recorded."""
    preserved = result.get("preserved") or {}
    answered = bool(share_reached and outcome in OUTCOMES_OK and preserved.get("date"))
    note = None if answered else f"this run did not reach the share ({outcome}): the PRESERVATION copy was not read"
    try:
        return protection.run(backup_root, to_root=to_root, share_answered=answered, share_note=note, budget_seconds=budget,
                              preserved_date=preserved.get("date"))
    except Exception as error:  # noqa: BLE001 -- never a failure of the preserve run
        return {"result": "ERROR", "reason": f"{type(error).__name__}: {str(error)[:250]}", "failed": False}


class Busy(Exception):
    """Another run holds the PRESERVATION directory."""


# --- small helpers ---------------------------------------------------------------------------------------------------


def _now() -> _dt.datetime:
    return _dt.datetime.now(_dt.timezone.utc)


def _instant(text: Any) -> _dt.datetime | None:
    if not isinstance(text, str) or not text:
        return None
    try:
        value = _dt.datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        return None
    return value if value.tzinfo else value.replace(tzinfo=_dt.timezone.utc)


def _hours(since: _dt.datetime, now: _dt.datetime) -> float:
    return round((now - since).total_seconds() / 3600.0, 2)


def _write_json_atomic(path: Path, value: Any) -> None:
    tmp = path.with_name(path.name + ".tmp")
    with open(tmp, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps(value, indent=1, sort_keys=True) + "\n")
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(tmp, path)


def _append_log(root: Path, record: dict[str, Any]) -> None:
    with open(root / LOG, "a", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps(record, sort_keys=True, default=str) + "\n")


def _read_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def read_record(dated: Path) -> dict[str, Any] | None:
    """The verification record of a dated directory of the PRESERVATION side, if this module wrote it for a verified copy."""
    rec = _read_json(Path(dated) / RECORD)
    if not isinstance(rec, dict) or rec.get("created_by") != CREATED_BY or rec.get("ok") is not True \
            or rec.get("date") != Path(dated).name or not (Path(dated) / COPY_DIR).is_dir():
        return None
    return rec


def classify(root: Path) -> dict[str, list[str]]:
    """The PRESERVATION directory's entries: ``verified`` (the lasting copy or a dated directory with this module's record),
    ``unverified`` (one without), ``staging`` / ``failed`` (what an earlier dated transfer left: ``.staging-*``, ``.failed-*``),
    ``foreign`` (anything else). The log is not listed. Read-only."""
    out: dict[str, list[str]] = {"verified": [], "unverified": [], "staging": [], "failed": [], "foreign": []}
    for p in sorted(Path(root).iterdir()):
        if p.name in (LOG, LOCK):
            continue
        plain = p.is_dir() and not p.is_symlink()
        if plain and (p.name == B.LASTING or B._is_date_name(p.name)):
            out["verified" if read_record(p) else "unverified"].append(p.name)
        elif plain and p.name.startswith(".staging-"):
            out["staging"].append(p.name)
        elif plain and p.name.startswith(".failed-"):
            out["failed"].append(p.name)
        else:
            out["foreign"].append(p.name)
    return out


# --- the local source: the newest verified BACKUP copy ---------------------------------------------------------------------


def verified_backups(backup_root: Path) -> list[tuple[str, dict[str, Any]]]:
    """``(date, BACKUP_VERIFIED.json)`` of every verified BACKUP copy, the lasting copy (CPD-0089) first, then newest first. Local
    reads only."""
    out = []
    if rec := B.read_record(Path(backup_root) / B.LASTING):
        out.append((B.LASTING, rec))
    for p in sorted(Path(backup_root).iterdir(), reverse=True):
        if p.is_dir() and not p.is_symlink() and B._is_date_name(p.name):
            rec = B.read_record(p)
            if rec:
                out.append((p.name, rec))
    return out


# --- the local state: the pending protection job ----------------------------------------------------------------------------


def read_state(backup_root: Path) -> dict[str, Any]:
    doc = _read_json(Path(backup_root) / STATE)
    return doc if isinstance(doc, dict) else {}


def _preserved(record: Mapping[str, Any]) -> dict[str, Any]:
    """What the local state keeps of a preserved copy: its identity, and the level each part of it was verified to."""
    out = {"date": record.get("date"), "backup_copy_id": record.get("source_backup_copy_id"), "preserved_copy_id": record.get("copy_id"),
           "at": record.get("at"), "bytes": record.get("bytes_copied")}
    if record.get("content_key"):
        out["content_key"] = record["content_key"]
    if record.get("policy"):
        other = record.get("other_states") or {}
        out.update(policy=record["policy"], protection_key=record.get("protection_key"),
                   releases=(record.get("required_states") or {}).get("releases"),
                   file_fixity=(record.get("file_fixity") or {}).get("result"), files=(record.get("file_fixity") or {}).get("files"),
                   required_states=len((record.get("required_states") or {}).get("states") or {}),
                   other_states=other.get("total"), other_states_not_verified=len(other.get("not_verified") or []),
                   verification_complete=record.get("verification_complete"))
    return out


def _note_state(backup_root: Path, result: dict[str, Any], source: tuple[str, dict[str, Any]] | None) -> None:
    """After a run: a preserved date clears the pending job and is recorded as the last preserved copy; anything else leaves the
    verified BACKUP copy as the PENDING PROTECTION JOB (D: only) with what the last attempt found."""
    state = read_state(backup_root)
    outcome = result["outcome"]
    if outcome in OUTCOMES_OK and result.get("preserved"):
        state["last_preserved"] = result["preserved"]
        state["pending"] = None
    elif source is not None and outcome not in OUTCOMES_OK:
        date, rec = source
        old = state.get("pending") if isinstance(state.get("pending"), dict) else {}
        same = old.get("date") == date and old.get("backup_copy_id") == rec.get("copy_id")
        state["pending"] = {
            "state": "PENDING_PRESERVATION", "protection": "D: only (BACKUP verified, PRESERVATION not yet verified)",
            "date": date, "backup_copy_id": rec.get("copy_id"), "since": rec.get("at"),
            "attempts": (old.get("attempts", 0) if same else 0) + 1,
            "first_attempt_utc": old.get("first_attempt_utc") if same else result["at"],
            "last_attempt_utc": result["at"], "last_outcome": outcome,
            "last_reason": (result.get("blocker") or result.get("reason") or "")[:300]}
    elif outcome in OUTCOMES_OK:
        state["pending"] = None
    state.update(schema="coprepan-csd-preserve-state/v1", updated_utc=utc_now())
    try:
        _write_json_atomic(Path(backup_root) / STATE, state)
    except OSError:
        pass                                              # D: is the first copy's disk; a state file that cannot be written is not the run's


# --- the hold: windows, sibling state, budgets -----------------------------------------------------------------------------


def parse_window(text: str):
    """``mon-fri@08:00-11:30`` or ``mon,tue@..`` -> a policy ``QuietWindow`` on the wall clock of Europe/Berlin."""
    from .. import resource_policy as R

    days_part, _, span = text.partition("@")
    start, _, end = span.partition("-")
    names = R.DAYS
    days: list[str] = []
    for chunk in days_part.lower().split(","):
        if "-" in chunk:
            a, _, b = chunk.partition("-")
            if a not in names or b not in names:
                raise ValueError(f"{text!r}: days are {names}")
            i, j = names.index(a), names.index(b)
            days += [names[k % 7] for k in range(i, j + 1 if j >= i else j + 8)]
        elif chunk in names:
            days.append(chunk)
        else:
            raise ValueError(f"{text!r}: days are {names}")
    if not days or not start or not end:
        raise ValueError(f"{text!r} is not DAYS@HH:MM-HH:MM")
    return R.QuietWindow(tuple(dict.fromkeys(days)), R._clock(start, "window start"), R._clock(end, "window end"), "share protection (operator window)")


def default_protection_windows() -> tuple:
    """The share protection window of the activation brief of 2026-12-17: Monday-Friday 08:00-11:30 (Europe/Berlin), the time
    COPREPAN_PreservationBackup and CO.RA.PAN's morning work have the share."""
    return (parse_window("mon-fri@08:00-11:30"),)


def share_hold(policy, runtime: Path | None, env, now: _dt.datetime, *, windows=None, ignore_windows: bool = False,
               gate=None) -> tuple[str, str] | None:
    """``(outcome, why)`` when no CSD copy may go to the share now, or ``None``. Reads local files and the clock only. In this
    order: the share-protection window; the operator's pause file; the maintenance calendar (no weekend) and the policy's quiet
    windows (CO.RA.PAN's night work) unless ``ignore_windows``; CO.RA.PAN's fresh observation of the share (degraded, slow,
    recovering: ``resource_policy.sibling_advisory``, CPD-0033/0051); the share gate's persisted back-off."""
    from .. import resource_policy as R

    local = R.local_time(now)
    for window in (default_protection_windows() if windows is None else windows):
        if window.covers(local):
            return R.DEFERRED_RESOURCE_PRIORITY, (f"share protection window {','.join(window.days)} {window.start:%H:%M}-"
                                                  f"{window.end:%H:%M} (Europe/Berlin): no CSD copy goes to the share")
    hold = R.maintenance_hold(policy, runtime, now, env, calendar=not ignore_windows)
    if hold:
        return hold
    if gate is not None:
        closed = gate.closed_because()
        if closed:
            return R.DEFERRED_SHARE_UNAVAILABLE, closed
    return None


def budgets(policy, now: _dt.datetime, env) -> dict[str, Any]:
    """The transfer's I/O budget: the policy's backup byte rate and minutes (CPD-0033), shortened to the trickle minutes while
    CO.RA.PAN reports the share slow but usable (CPD-0051)."""
    from .. import resource_policy as R

    minutes = policy.backup["max_minutes"]
    throttle = R.maintenance_throttle(policy, now, env)
    if throttle is not None:
        minutes = min(minutes, throttle["backup_max_minutes"])
    return {"max_bytes_per_second": policy.backup["max_bytes_per_second"], "max_minutes": minutes,
            "trickle": throttle["basis"] if throttle else None}


# --- the single-run lock and the staging directories -----------------------------------------------------------------------


def _acquire_lock(to_root: Path) -> dict[str, Any]:
    from . import lock_recovery as L

    path = to_root / LOCK
    fields = {"created_by": CREATED_BY, "started_utc": utc_now(), **L.own_lock_fields()}
    for attempt in (1, 2):
        try:
            with open(path, "x", encoding="utf-8", newline="\n") as handle:
                handle.write(json.dumps(fields, sort_keys=True))
                handle.flush()
                os.fsync(handle.fileno())
            return fields
        except FileExistsError:
            text = path.read_text(encoding="utf-8", errors="replace") if path.exists() else ""
            try:
                holder = json.loads(text)
            except ValueError:
                holder = None
            orphaned, why = L.judge(holder, host=L.this_host())
            if attempt == 1 and orphaned and path.exists() and path.read_text(encoding="utf-8", errors="replace") == text:
                os.remove(path)                                 # our own lock of a run that provably no longer exists
                continue
            raise Busy(f"{path}: another preserve run holds the PRESERVATION directory ({why}): {text[:200]}") from None
    raise Busy(f"{path}: the lock could not be taken")


def _release_lock(to_root: Path, fields: dict[str, Any]) -> None:
    path = to_root / LOCK
    try:
        if _read_json(path) == fields:
            os.remove(path)
    except OSError:
        pass


# --- the verification of the PRESERVATION copy (bounded, resumable) ---------------------------------------------------------


_ADDRESSED_DIRS = ("objects", "retired", "quarantine")       # files named by the SHA-256 of their bytes


def _addressed(rel: Path) -> str | None:
    """The SHA-256 a content-addressed file is named by (``objects/<aa>/<sha>.parquet``), else ``None``."""
    stem = rel.name[: -len(".parquet")] if rel.name.endswith(".parquet") else ""
    if rel.parts and rel.parts[0] in _ADDRESSED_DIRS and len(stem) == 64 and all(c in "0123456789abcdef" for c in stem):
        return stem
    return None


def _payload_listing(root: Path) -> dict[str, tuple[Path, int, int]]:
    """``relative path -> (path, size, mtime_ns)`` of every payload file of a store copy (copy state left out). One directory listing
    per directory (``os.scandir``; on Windows size and time come with the listing): no look per file over a share."""
    from . import copying

    out: dict[str, tuple[Path, int, int]] = {}
    pending = [Path(root)]
    while pending:
        here = pending.pop()
        with os.scandir(here) as entries:
            for entry in entries:
                path = Path(entry.path)
                if entry.is_dir(follow_symlinks=False):
                    pending.append(path)
                elif entry.is_file(follow_symlinks=False):
                    rel = path.relative_to(root)
                    if not copying._is_copy_state(rel):
                        stat = entry.stat(follow_symlinks=False)
                        out[rel.as_posix()] = (path, stat.st_size, stat.st_mtime_ns)
    return out


def _complete_last_line(path: Path) -> int:
    """Drop an unterminated last line of an append-only register (a run cut off while writing it): such a line never was a completed
    check. Returns the bytes dropped."""
    try:
        size = path.stat().st_size
    except OSError:
        return 0
    if not size:
        return 0
    with open(path, "r+b") as handle:
        handle.seek(size - 1)
        if handle.read(1) == b"\n":
            return 0
        end, keep = size, 0
        while end and not keep:
            start = max(0, end - 65536)
            handle.seek(start)
            cut = handle.read(end - start).rfind(b"\n")
            keep, end = (start + cut + 1 if cut >= 0 else 0), start
        handle.truncate(keep)
    return size - keep


class _FileLedger:
    """What this copy's bytes were found to be, file by file: a file of the same size and modification time is not read from the
    share again while the entry is younger than ``max_age_days`` (the rule the verification's own fixity evidence follows). Kept
    beside the copy, never inside its payload; appended in small batches, so a run cut off loses at most the last batch."""

    BATCH = 100

    def __init__(self, path: Path | None, max_age_days: float) -> None:
        self.path, self.max_age, self.rows, self.pending, self.reused, self.read = path, max_age_days, {}, [], 0, 0
        if path is not None and path.is_file():
            _complete_last_line(path)
            for line in path.read_text(encoding="utf-8").splitlines():
                try:
                    row = json.loads(line)
                    self.rows[row["path"]] = row
                except (ValueError, KeyError):
                    continue

    def known(self, rel: str, size: int, mtime_ns: int) -> str | None:
        row = self.rows.get(rel)
        if not row or row.get("size") != size or row.get("mtime_ns") != mtime_ns:
            return None
        at = _instant(row.get("verified_utc"))
        if at is None or (_now() - at).total_seconds() > self.max_age * 86400:
            return None
        self.reused += 1
        return row.get("sha256")

    def note(self, rel: str, size: int, mtime_ns: int, sha256: str) -> None:
        row = {"path": rel, "size": size, "mtime_ns": mtime_ns, "sha256": sha256, "verified_utc": utc_now()}
        self.rows[rel] = row
        self.pending.append(row)
        self.read += 1
        if len(self.pending) >= self.BATCH:
            self.flush()

    def flush(self) -> None:
        if self.path is None or not self.pending:
            self.pending = []
            return
        with open(self.path, "a", encoding="utf-8", newline="\n") as handle:
            handle.write("".join(json.dumps(row, sort_keys=True) + "\n" for row in self.pending))
        self.pending = []


def protection_key(store_dir: Path | str) -> dict[str, Any]:
    """What a copy of this store protects: the frozen releases (with their manifests) and, of the newest state, the membership, the
    layer versions and every segment its member tables bind (the corpus-scoped tables, decision and exclusion rows, are history).
    Two stores with the same key hold the same releases and the same current corpus; they differ at most in history."""
    from .identity import sha256_bytes, sha256_file

    store = Store(Path(store_dir))
    releases, newest = {}, None
    for state in store.states():
        path = store.release_dir(state) / "CSD_RELEASE.json"
        manifest = json.loads(path.read_text(encoding="utf-8"))
        if manifest.get("freeze_kind") == "release":
            releases[state] = sha256_file(path)
        at = (str(manifest.get("frozen_utc") or ""), state)
        if newest is None or at > newest[0]:
            newest = (at, manifest)
    head = newest[1] if newest else {}
    layers = json.dumps({name: layer.get("versions") for name, layer in (head.get("layers") or {}).items()}, sort_keys=True)
    content = None
    if newest:
        import pyarrow.parquet as pq

        directory = store.release_dir(newest[0][1])
        spec = json.loads((directory / "CORPUS_SPEC.json").read_text(encoding="utf-8"))
        history = {table["name"] for table in spec.get("tables") or [] if table.get("kind") == "corpus_scoped"}
        bound = sorted((r["table"], r["layer"], r["segment"], r["mode"], r["parts"])
                       for r in pq.read_table(directory / "SEGMENTS.parquet").to_pylist() if r["table"] not in history)
        content = sha256_bytes(json.dumps(bound, default=str).encode("utf-8"))
    return {"releases": releases, "head_membership_sha256": head.get("membership_sha256"), "head_layers": layers,
            "head_content_sha256": content}


def _clear_dead_writer_lock(store_dir: Path) -> None:
    """A transfer that was killed leaves the BACKUP copy's writer lock behind; it is taken over only when its owner provably no longer
    exists (``lock_recovery``). A lock of a living process stands."""
    from . import lock_recovery as L

    path = store_dir / ".writer.lock"
    holder = _read_json(path)
    if holder is None or not L.judge(holder, host=L.this_host())[0]:
        return
    try:
        L.recover(store_dir, actor="csd preserve")
    except (StoreError, OSError, ValueError):
        pass                                                  # the copy then answers BLOCKED_LOCK, as before


class _VerifyStop:
    """``stop`` of the copy's verification: the verification's own time budget, and the same hold as the transfer (re-read at
    most every ``POLL_SECONDS``). ``outcome`` names what stopped it."""

    def __init__(self, hold: Callable[[], tuple[str, str] | None] | None, max_minutes: float | None,
                 clock: Callable[[], float] = time.monotonic) -> None:
        self.hold, self.clock = hold, clock
        self.deadline = clock() + max_minutes * 60.0 if max_minutes else None
        self.max_minutes = max_minutes
        self.last_poll = float("-inf")
        self.outcome: str | None = None

    def __call__(self) -> str | None:
        now = self.clock()
        if self.deadline is not None and now > self.deadline:
            self.outcome = "STOPPED_TIME_BUDGET"
            return f"the verification's time budget ({self.max_minutes:g} min) is spent"
        if self.hold is not None and now - self.last_poll >= POLL_SECONDS:
            self.last_poll = now
            held = self.hold()
            if held:
                self.outcome = "STOPPED_HELD"
                return f"{held[0]}: {held[1]}"
        return None


def _verify_copy(source: Path, copy_dir: Path, *, stop: Callable[[], str | None],
                 seal_max_age_days: float, ledger: "_FileLedger | None" = None,
                 other_budget: Callable[[], Callable[[], str | None]] | None = None) -> dict[str, Any]:
    """The PRESERVATION copy's own verification (policy /2, CPD-0070), resumable. Three levels, never one for another:

    * ``file_fixity``: content-addressed objects by the fixity of a state's verification or, where no verified state binds them,
      by hashing them here against their name (the other files are read back and compared by the run that wrote them);
    * ``required_states``: the release-pinned, base and head states (``copying.verification_order``), each verified on this copy and
      sealed (``verify.verify_states``). No time budget: ``stop`` is the hold alone (share windows, CO.RA.PAN's priority);
    * ``other_states``: the historical working states. They are verified only under ``other_budget`` (an explicit budget, started
      when their turn comes); what has
      no seal of this copy is listed as not verified and claimed nowhere.

    ``outcome``: ``PASS`` (the first two levels passed), ``FAIL`` or ``INCOMPLETE``."""
    from . import copying, verify
    from .identity import sha256_file

    out: dict[str, Any] = {"mode": POLICY, "states": {}}
    started = time.perf_counter()

    def incomplete(reason: str | None) -> dict[str, Any]:
        return {**out, "outcome": verify.INCOMPLETE, "ok": False, "stopped": reason}

    _complete_last_line(copy_dir / "EVIDENCE.jsonl")
    copy = Store(copy_dir)
    order = copying.verification_order(copy)
    tiers = dict(order)
    sealed_before = {p.stem for p in (copy_dir / "seals").glob("*.json")} if (copy_dir / "seals").is_dir() else set()

    seen: dict[tuple[str, str], Any] = {}                     # the states share their objects: each is looked at once per run

    def sealed(state: str) -> bool:
        return state in sealed_before and copy.copy_id is not None \
            and not verify.check_seal(copy, state, max_age_days=seal_max_age_days, seen=seen)

    def run(states: list[str], halt: Callable[[], str | None]) -> dict[str, Any]:
        res = verify.verify_states(copy, states, stop=halt, resume=True)
        for state, r in res["results"].items():
            fixity, content = r.get("fixity") or {}, r.get("content") or {}
            out["states"][state] = {"ok": bool(r.get("ok")), "outcome": r.get("outcome"), "tier": tiers[state],
                                    "copy_binding": r.get("copy_binding"), "basis": "verified now", "seconds": r.get("seconds"),
                                    "fixity": {k: fixity.get(k) for k in ("objects", "checked", "reused", "rotated", "failed", "bytes_read")},
                                    "content": {k: content.get(k) for k in ("parts", "checked", "reused", "failed", "coverage")}}
        return res

    def take(state: str) -> None:
        out["states"][state] = {"ok": True, "outcome": "PASS", "tier": tiers[state], "copy": copy.copy_id,
                                "basis": "the passing seal of an earlier attempt on this copy"}

    required = [s for s, tier in order if tier != "other"]
    others = [s for s, tier in order if tier == "other"]
    todo = []
    for state in required:
        reason = stop()                                        # checking a seal reads the share too: the hold applies between states
        if reason:
            return incomplete(reason)
        take(state) if sealed(state) else todo.append(state)
    reason = stop()
    if reason:
        return incomplete(reason)
    if todo:
        res = run(todo, stop)
        if res["failed"]:
            return {**out, "outcome": "FAIL", "ok": False,
                    "problems": [f"{s}: {res['results'][s].get('outcome')}" for s in res["failed"]]}
        if res["not_verified"]:
            return incomplete(res["stopped"])
        copy = Store(copy_dir)                                                # the first verification gives the copy its id
        sealed_before |= set(res["verified"])
    rest = []
    for state in others:
        reason = stop()
        if reason:
            return incomplete(reason)
        take(state) if sealed(state) else rest.append(state)
    if rest and other_budget is not None:
        res = run(rest, other_budget())
        if res["failed"]:
            return {**out, "outcome": "FAIL", "ok": False,
                    "problems": [f"{s}: {res['results'][s].get('outcome')}" for s in res["failed"]]}
        copy = Store(copy_dir)
        rest = res["not_verified"]
    sealed_objects: set[str] = set()
    for state in out["states"]:
        sealed_objects |= set((_read_json(verify._seal_path(copy, state)) or {}).get("objects") or {})
    listing = _payload_listing(copy_dir)
    addressed = {rel: v for rel, v in listing.items() if _addressed(Path(rel))}
    unbound = {rel: v for rel, v in addressed.items() if _addressed(Path(rel)) not in sealed_objects}
    bad = []
    try:
        for rel, (path, size, mtime) in sorted(unbound.items()):
            found = ledger.known(rel, size, mtime) if ledger else None
            if found is None:
                reason = stop()
                if reason:
                    return incomplete(reason)
                found = sha256_file(path)
                if ledger:
                    ledger.note(rel, size, mtime, found)
            if found != _addressed(Path(rel)):
                bad.append(rel)
    finally:
        if ledger:
            ledger.flush()
    out["objects"] = {"sealed": len(sealed_objects), "hashed_here": len(unbound), "failed": bad[:20]}
    out["seconds"] = round(time.perf_counter() - started, 3)
    if bad:
        return {**out, "outcome": "FAIL", "ok": False, "problems": [f"{rel}: bytes do not hash to its name" for rel in bad[:20]]}
    releases = sorted(protection_key(source)["releases"])
    out["levels"] = {
        "file_fixity": {"result": "PASS", "files": len(listing), "bytes": sum(v[1] for v in listing.values()),
                        "content_addressed": len(addressed), "hashed_outside_the_verified_states": len(unbound)},
        "required_states": {"result": "PASS", "states": {s: tiers[s] for s in required}, "releases": releases},
        "other_states": {"total": len(others), "verified": len(others) - len(rest), "not_verified": sorted(rest)}}
    ok = bool(required) and all(out["states"][s]["ok"] for s in required)
    return {**out, "outcome": "PASS" if ok else "FAIL", "ok": ok, "copy_id": copy.copy_id}


# --- the run ---------------------------------------------------------------------------------------------------------------


# --- the status view -------------------------------------------------------------------------------------------------------


def status(backup_root: Path | str, to_root: Path | str | None = None, *, now: _dt.datetime | None = None,
           backlog_hours: float = BACKLOG_HOURS_DEFAULT, check_share: bool = False,
           stale_hours: float = B.STALE_HOURS_DEFAULT) -> dict[str, Any]:
    """Where the protection of the CSD stands. Local reads only, unless ``check_share`` lists the PRESERVATION directory (a few
    small records; no copy is read). ``protection``: ``FULL`` (the newest verified BACKUP copy is also preserved and verified),
    ``PENDING_PRESERVATION`` (it is on D: only; a pending protection job, within the limit), ``BACKLOG_EXCEEDED`` (the oldest
    unpreserved verified copy is older than ``backlog_hours``), ``NO_VERIFIED_BACKUP``. Full protection is claimed only for a date
    whose BACKUP and PRESERVATION copies are both verified."""
    now = now or _now()
    backup_root = Path(backup_root)
    backups = verified_backups(backup_root)
    local = read_state(backup_root)
    last = local.get("last_preserved") if isinstance(local.get("last_preserved"), dict) else None
    preserved: dict[str, dict[str, Any]] = {last["date"]: last} if last and last.get("date") else {}
    out: dict[str, Any] = {"event": "preserve_status", "at": utc_now(), "backup_root": str(backup_root), "share_checked": False,
                           "preserved_basis": "local record (preserve_state.json); the share was not contacted"}
    if check_share and to_root is not None:
        try:
            seen = classify(Path(to_root))
            preserved = {}
            for name in seen["verified"]:
                rec = read_record(Path(to_root) / name) or {}
                preserved[name] = _preserved(rec)
            out.update(share_checked=True, preserved_basis="PRESERVE_VERIFIED.json on PRESERVATION", to_root=str(to_root),
                       share_unrecorded=seen["unverified"], share_staging=seen["staging"], share_failed=seen["failed"])
        except OSError as error:
            out["share_error"] = f"{type(error).__name__}: {str(error)[:200]}"
    newest_p = max(preserved) if preserved else None
    out["newest_verified_backup"] = ({"date": backups[0][0], "copy_id": backups[0][1].get("copy_id"), "verified_at": backups[0][1].get("at"),
                                      "age_hours": _hours(_instant(backups[0][1].get("at")) or now, now)} if backups else None)
    out["newest_preserved_copy"] = preserved[newest_p] | {"age_hours": _hours(_instant(preserved[newest_p].get("at")) or now, now)} if newest_p else None
    # pending: every verified BACKUP copy newer than the newest preserved date is on D: only; the oldest sets the backlog age
    pending = [(d, r) for d, r in backups if newest_p is None or d > newest_p]
    if backups and backups[0][0] == B.LASTING:               # one copy: what counts is whether PRESERVATION holds the same content
        from . import lasting

        since = lasting.pending_since(backups[0][1], last or {})
        pending = [(B.LASTING, {**backups[0][1], "at": since})] if since else []
    both = sorted(d for d, r in backups if d in preserved and preserved[d].get("backup_copy_id") in (None, r.get("copy_id")))
    out["fully_protected_date"] = both[-1] if both else None
    if both and both[-1] == B.LASTING:
        out["fully_protected_at"] = preserved[B.LASTING].get("at")
    out["pending"] = [{"date": d, "state": "PENDING_PRESERVATION", "protection": "D: only", "backup_verified_at": r.get("at"),
                       "age_hours": _hours(_instant(r.get("at")) or now, now)} for d, r in pending]
    job = local.get("pending") if isinstance(local.get("pending"), dict) else None
    if job:
        out["last_attempt"] = {k: job.get(k) for k in ("date", "attempts", "first_attempt_utc", "last_attempt_utc", "last_outcome", "last_reason")}
    if not backups:
        out["protection"] = "NO_VERIFIED_BACKUP"
    elif not pending:
        out["protection"] = "FULL"
    else:
        oldest = min(out["pending"], key=lambda p: p["backup_verified_at"] or "")
        exceeded = oldest["age_hours"] > backlog_hours
        out["protection"] = "BACKLOG_EXCEEDED" if exceeded else "PENDING_PRESERVATION"
        out["backlog"] = {"limit_hours": backlog_hours, "oldest_pending_date": oldest["date"], "oldest_pending_age_hours": oldest["age_hours"],
                          "exceeded": exceeded}
        if exceeded:
            out["backlog_warning"] = (f"BACKLOG: the verified BACKUP copy of {oldest['date']} has been the only copy for "
                                      f"{oldest['age_hours']} h (limit {backlog_hours} h); PRESERVATION has not caught up")
    newest = backups_newest(backup_root, stale_hours=stale_hours, now=now)
    out["backup_age_hours"] = newest["age_hours"]
    out["backup_stale"] = newest["stale"]
    if newest["stale"]:
        out["attention"] = [newest["attention"]]
    prot = protection.read_status(backup_root)               # local file written by the last run's fixity rotation (CSD-3)
    out["protection_fixity"] = ({"updated_utc": prot.get("updated_utc"), "copies": {
        role: {k: c.get(k) for k in ("date", "copy_id", "last_full_verification_utc", "last_rotation_utc", "oldest_object_evidence_utc",
                                      "result", "skip")} for role, c in (prot.get("copies") or {}).items()}} if prot
                                else {"note": "no fixity rotation has run yet (protection_status.json is absent)"})
    if prot.get("attention"):
        out["attention"] = [*out.get("attention", []), *prot["attention"]]
    out["summary"] = _summary(out)
    return out


def _summary(s: dict[str, Any]) -> str:
    nb, npc = s.get("newest_verified_backup"), s.get("newest_preserved_copy")
    head = {"FULL": "FULL protection", "PENDING_PRESERVATION": "PENDING PRESERVATION (D: only)",
            "BACKLOG_EXCEEDED": "BACKLOG EXCEEDED (D: only)", "NO_VERIFIED_BACKUP": "no verified BACKUP copy"}[s["protection"]]
    age = s.get("backup_age_hours")
    return (f"{head}; newest verified BACKUP {nb and nb['date']} (age {age} h{', STALE' if s.get('backup_stale') else ''}); "
            f"newest preserved {npc and npc['date']}; "
            f"fully protected through {s.get('fully_protected_date')}; pending dates {[p['date'] for p in s['pending']]}")


STATUS_EXIT = {"FULL": 0, "PENDING_PRESERVATION": 0, "BACKLOG_EXCEEDED": 1, "NO_VERIFIED_BACKUP": 3}


def status_exit(out: dict[str, Any]) -> int:
    """``STATUS_EXIT``, except that a protection that reads ``FULL`` or pending while the newest verified BACKUP copy is stale is 3."""
    code = STATUS_EXIT[out["protection"]]
    if any(str(a).startswith("PROTECTION_COPY_DAMAGED") for a in out.get("attention") or []):
        return 1
    return 3 if code == 0 and out.get("backup_stale") else code

__all__ = ["status", "status_exit", "exit_code", "classify", "read_record", "verified_backups", "share_hold", "budgets", "parse_window",
           "default_protection_windows", "read_state", "protection_key", "backups_newest", "RECORD", "LOG", "STATE", "LOCK", "EXIT_CODES",
           "STATUS_EXIT", "POLICY", "LEDGER", "BACKLOG_HOURS_DEFAULT"]
