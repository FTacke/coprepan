"""The local-first PRESERVATION step of the CSD protection copies (operator decision of 2026-12-17, binding for both corpora).

The order of creation and transfer is: build the protection copy ONCE, locally on D: (``backup.run_backup``, which verifies it
and records ``BACKUP_VERIFIED.json``); then transfer THAT verified copy to PRESERVATION (this module), instead of building a
second copy from the working store. The long-term roles of PRESERVATION and BACKUP are unchanged; only the operative order is.

    <backup root>/<YYYY-MM-DD>/store                 the BACKUP copy (local, D:), made and verified by ``csd_press backup``
    <backup root>/preserve_state.json                the pending protection job and the last preserved copy (local; no share needed)
    <backup root>/preserve_log.jsonl                 every run of this step, deferrals included (append-only, local)
    <to root>/<YYYY-MM-DD>/store                     the PRESERVATION copy: ``copying.copy_store`` of the BACKUP copy
    <to root>/<YYYY-MM-DD>/PRESERVE_VERIFIED.json    the durable proof, written only after the copy was verified in full
    <to root>/<YYYY-MM-DD>/STAGING_OWNER.json        who staged it (provenance; kept)
    <to root>/.staging-<date>-<token>/               a transfer in progress (owner marker + ``store``), then ONE rename
    <to root>/preserve_log.jsonl                     what touched the share (append-only)

What "preserved" means here. ``copy_store`` copies the store without its copy state; then the new copy is verified ON THE
SHARE by :func:`_verify_copy`, so the PRESERVATION copy has its OWN ``COPY_ID`` and its own copy-bound evidence and seals; the
BACKUP copy's identity is recorded in ``PRESERVE_VERIFIED.json`` (``source_backup_copy_id``) and must differ from the new copy's.
The verification (2026-12-17, after the first run on the share did not finish base-1 in 2 h 25 min: one file-system look per
PART, ~70 ms each over the share): the copy's payload equals the BACKUP copy (same files and sizes; SHA-256 of every file that
is not content-addressed); every state is verified on this copy in one run (``verify.verify_states``, as the BACKUP copy) -- the
copy starts without evidence, each distinct object is read once, release-pinned, base and head states first; every content-addressed file no seal covers is hashed. It is bounded (``verify_max_minutes``, and the hold) and resumable:
it stops between objects, the evidence done stays on the copy, and the next run continues the verification of the same staging
without a second transfer. The BACKUP copy is read, never the working store: nothing is packaged twice. The only reads from
the share are the new copy's own verification.

Protection state (stated, never implied). A verified BACKUP copy that is not yet preserved is a PENDING PROTECTION JOB: it is on
D: only. FULL protection of a date exists only when both copies of it are verified. The state file and ``status`` say so; a
backlog older than the limit (default: ``pending.max_age_hours`` of ``config/resource_policy.json``, 72 h) is a warning.
A bounded, monitored backlog of D:-only state is accepted by the operator; an unbounded one is not.

Safety rules (as ``backup.py``): a dated directory without this module's record is never counted, reused, overwritten or removed
-- it is reported; the copy is written into a uniquely named staging directory with an owner marker and becomes visible by one
rename; an own staging leftover of a dead run is promoted without a second transfer when it already holds a verified record for
the date, its verification is resumed when it is a transfer of the same date from the same BACKUP copy whose payload is proven
equal to that copy (:func:`compare_with_source`), and removed otherwise; a foreign one is never touched; one run at a time per
PRESERVATION directory (``.preserve.lock``,
judged by host, pid and process start time like the store's writer lock). Retention keeps the newest ``keep`` verified preserved
copies and never removes the newest, an unrecorded directory or one that holds anything besides the copy, its record and the
owner marker.

When it runs. ``hold`` (see :func:`share_hold`) is consulted before the share is touched and between files during the transfer:
the share-protection window (default Monday-Friday 08:00-11:30, Europe/Berlin), the policy's calendar and quiet windows, the
operator's pause file, CO.RA.PAN's observation of the share (degraded, slow, recovering) and the share gate's back-off. The
transfer is paced to the policy's backup byte rate and bounded by its minutes; a hold or the budget ending stops it between
files, removes the half-written staging and leaves the pending job standing. The verification of a whole copy re-reads the hold
between objects and has its own budget (``verify_max_minutes``); a stop there keeps the staging for the next run.
"""

from __future__ import annotations

import datetime as _dt
import json
import os
import shutil
import time
import types
import uuid
from pathlib import Path
from typing import Any, Callable, Mapping

from . import backup as B
from . import protection
from .store import Store, StoreError, utc_now

RECORD = "PRESERVE_VERIFIED.json"
FAILED_RECORD = "PRESERVE_VERIFY_FAILED.json"   # the lasting copy failed a verification: its record under another name
LOG = "preserve_log.jsonl"
STATE = "preserve_state.json"
OWNER = "STAGING_OWNER.json"
LOCK = ".preserve.lock"
COPY_DIR = B.COPY_DIR
CREATED_BY = "csd_press preserve"
KEEP_DEFAULT = 7
BACKLOG_HOURS_DEFAULT = 72                      # config/resource_policy.json pending.max_age_hours (CPD-0033), the CLI's default
SOURCE_SEAL_MAX_AGE_DAYS = 30                   # a seal's age is not the BACKUP copy's integrity (sizes, mtimes and ids are checked)
STAGING_PREFIX = ".staging-"
FAILED_PREFIX = ".failed-"
POLL_SECONDS = 5.0                              # how often the hold is re-read during a transfer (between files)
POLICY = "coprepan-csd-preservation/2"          # CPD-0070: what a preserved copy is, and when a new one is made
LEDGER = "FILE_FIXITY.jsonl"                    # beside the copy: the files whose bytes were already read on PRESERVATION
REFRESH_DAYS = 30                               # a preserved copy older than this is made again even when nothing new has to be protected

OUTCOMES_OK = ("PRESERVED", "ALREADY_PRESERVED")
EXIT_CODES = {"PRESERVED": 0, "ALREADY_PRESERVED": 0,
              "NO_VERIFIED_BACKUP": 3, "SOURCE_NOT_INTACT": 1,
              "SCHEDULED_PAUSE": 3, "DEFERRED_RESOURCE_PRIORITY": 3, "DEFERRED_SHARE_UNAVAILABLE": 3,
              "STOPPED_HELD": 3, "STOPPED_TIME_BUDGET": 3,
              "SHARE_UNAVAILABLE": 3, "REFUSED": 3, "BLOCKED_ACTIVE": 3, "BLOCKED_LOCK": 3,
              "BLOCKED_UNRECORDED_PRESENT": 3, "BLOCKED_FAILED_PRESENT": 3,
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


class Stopped(Exception):
    """The transfer must stop between two files: the hold applies, or the time budget is spent."""

    def __init__(self, outcome: str, reason: str) -> None:
        super().__init__(reason)
        self.outcome, self.reason = outcome, reason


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


def _tree(path: Path) -> tuple[int, int]:
    files = nbytes = 0
    for p in path.rglob("*"):
        if p.is_file() and not p.is_symlink():
            files += 1
            nbytes += p.stat().st_size
    return files, nbytes


def read_record(dated: Path) -> dict[str, Any] | None:
    """The verification record of a dated directory of the PRESERVATION side, if this module wrote it for a verified copy."""
    rec = _read_json(Path(dated) / RECORD)
    if not isinstance(rec, dict) or rec.get("created_by") != CREATED_BY or rec.get("ok") is not True \
            or rec.get("date") != Path(dated).name or not (Path(dated) / COPY_DIR).is_dir():
        return None
    return rec


def classify(root: Path) -> dict[str, list[str]]:
    """The PRESERVATION directory's entries: ``verified`` (dated, with this module's record), ``unverified`` (dated, none),
    ``staging`` (``.staging-*``), ``failed`` (``.failed-*``), ``foreign`` (anything else; never touched). The log is not listed."""
    out: dict[str, list[str]] = {"verified": [], "unverified": [], "staging": [], "failed": [], "foreign": []}
    for p in sorted(Path(root).iterdir()):
        if p.name in (LOG, LOCK):
            continue
        if p.is_dir() and not p.is_symlink() and B._is_date_name(p.name):
            out["verified" if read_record(p) else "unverified"].append(p.name)
        elif p.is_dir() and not p.is_symlink() and p.name.startswith(STAGING_PREFIX):
            out["staging"].append(p.name)
        elif p.is_dir() and not p.is_symlink() and p.name.startswith(FAILED_PREFIX):
            out["failed"].append(p.name)
        else:
            out["foreign"].append(p.name)
    return out


# --- the local source: the newest verified BACKUP copy ---------------------------------------------------------------------


def verified_backups(backup_root: Path, *, lasting: bool = True) -> list[tuple[str, dict[str, Any]]]:
    """``(date, BACKUP_VERIFIED.json)`` of every verified BACKUP copy, the lasting copy (CPD-0089) first, then newest first. Local
    reads only."""
    out = []
    if lasting and (rec := B.read_record(Path(backup_root) / B.LASTING)):
        out.append((B.LASTING, rec))
    for p in sorted(Path(backup_root).iterdir(), reverse=True):
        if p.is_dir() and not p.is_symlink() and B._is_date_name(p.name):
            rec = B.read_record(p)
            if rec:
                out.append((p.name, rec))
    return out


def check_source(dated: Path, record: dict[str, Any], *, max_age_days: float = SOURCE_SEAL_MAX_AGE_DAYS) -> list[str]:
    """What stands between the BACKUP copy and its transfer; ``[]`` means none. Cheap and local -- no object is re-hashed and the
    working store is never read: the record names this copy (``COPY_ID``), the id is bound to this physical copy, every state
    has its own seal that still matches the objects' sizes and mtimes, and the copy still holds as many files and bytes as the
    record says the verified copy had."""
    from . import copying, verify
    from .identity import sha256_file

    store_dir = Path(dated) / COPY_DIR
    try:
        store = Store(store_dir)
    except StoreError as error:
        return [str(error)]
    problems: list[str] = []
    if record.get("copy_id") != store.copy_id:
        problems.append(f"the record names copy {record.get('copy_id')}, the copy holds {store.copy_id}")
    try:
        bound = store.copy_binding_problem()
    except (OSError, ValueError) as error:
        bound = f"the copy binding is unreadable ({type(error).__name__})"
    if bound:
        problems.append(bound)
    states = store.states()
    if not states:
        problems.append("the copy holds no state")
    # CPD-0079: a carried state has no seal on this copy (its manifest must be the one carried); a state the record lists as not
    # verified claims nothing -- the PRESERVATION copy is verified on its own and compared file by file with this one
    carried = record.get("carried") or {}
    unverified = {x.get("state") for x in record.get("not_verified") or []}
    for sha, seen in (record.get("unsealed_objects") or {}).items():
        st = verify.object_stat(store, sha)
        if seen is None or st is None or list(st) != list(seen):
            problems.append(f"segment {sha}: changed or missing since it was hashed on this copy")
    for state in states:
        if state in unverified:
            continue
        try:
            if state in carried:
                if sha256_file(store.release_dir(state) / "CSD_RELEASE.json") != carried[state].get("manifest_sha256"):
                    problems.append(f"{state}: the manifest is not the one carried")
                continue
            problems += verify.check_seal(store, state, max_age_days=max_age_days)
        except (OSError, ValueError, KeyError) as error:
            problems.append(f"{state}: the seal cannot be read ({type(error).__name__}: {error})"[:300])
    files = nbytes = 0
    for p in store_dir.rglob("*"):
        if p.is_file() and not p.is_symlink() and not copying._is_copy_state(p.relative_to(store_dir)):
            files += 1
            nbytes += p.stat().st_size
    if isinstance(record.get("files_copied"), int) and files != record["files_copied"]:
        problems.append(f"the copy holds {files} files, the verified copy had {record['files_copied']}")
    if isinstance(record.get("bytes_copied"), int) and nbytes != record["bytes_copied"]:
        problems.append(f"the copy holds {nbytes} bytes, the verified copy had {record['bytes_copied']}")
    return problems[:20]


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
        if result.get("covered"):
            state["covered"] = result["covered"]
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


class _Pacer:
    """Stands in for ``shutil`` inside ``copying`` for the length of one ``copy_store`` call: before every file the hold and the
    time budget are checked (``Stopped`` ends the transfer between files), after it the byte rate is kept."""

    def __init__(self, hold: Callable[[], tuple[str, str] | None] | None, bytes_per_second: int | None, max_minutes: float | None,
                 sleep: Callable[[float], None], clock: Callable[[], float] = time.monotonic) -> None:
        self.hold, self.rate, self.deadline_s = hold, bytes_per_second, (max_minutes * 60.0 if max_minutes else None)
        self.sleep, self.clock = sleep, clock
        self.t0 = clock()
        self.last_poll = float("-inf")
        self.files = self.bytes = 0
        self.slept = 0.0

    def check(self) -> None:
        now = self.clock()
        if self.deadline_s is not None and now - self.t0 > self.deadline_s:
            raise Stopped("STOPPED_TIME_BUDGET", f"the transfer's time budget ({self.deadline_s / 60:.0f} min) is spent")
        if self.hold is not None and now - self.last_poll >= POLL_SECONDS:
            self.last_poll = now
            held = self.hold()
            if held:
                raise Stopped("STOPPED_HELD", f"{held[0]}: {held[1]}")

    def copyfile(self, src, dst, **kwargs):
        self.check()
        started = self.clock()
        out = shutil.copyfile(src, dst, **kwargs)
        size = os.path.getsize(dst)
        self.files += 1
        self.bytes += size
        if self.rate:
            wait = size / self.rate - (self.clock() - started)
            if wait > 0:
                self.slept += wait
                self.sleep(wait)
        return out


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


def _remove_tree(path: Path, why: str, root: Path, log: list[dict[str, Any]]) -> None:
    files, nbytes = _tree(path)
    receipt = {"event": "remove", "at": utc_now(), "dir": path.name, "files": files, "bytes": nbytes, "why": why}
    try:
        shutil.rmtree(path)
    except OSError as error:
        receipt.update(outcome="REMOVE_FAILED", error=f"{type(error).__name__}: {error}"[:300])
    else:
        receipt["outcome"] = "REMOVED"
    _append_log(root, receipt)
    log.append({k: receipt[k] for k in ("dir", "files", "bytes", "outcome", "why")})


def _handle_staging(to_root: Path, names: list[str], *, sources: Mapping[str, str | None], max_age_days: float) -> dict[str, Any]:
    """Own staging leftovers (an owner marker of this module; the run holding the lock is the only live one). ``sources``: the dates
    of the verified BACKUP copies with their copy ids. One that already holds a verified record is ``resumable`` (promoted by one
    rename); one that is a transfer, complete or not, of a BACKUP copy that still exists is the ``candidate`` to be carried on --
    also when a newer BACKUP copy exists meanwhile: what was begun is finished first. Anything else of ours is removed. A staging
    directory without our marker is foreign: reported, never touched."""
    from . import verify

    out: dict[str, Any] = {"removed": [], "resumable": None, "candidate": None, "foreign": []}
    own: list[tuple[str, str, Path, dict[str, Any]]] = []
    for name in names:
        path = to_root / name
        owner = _read_json(path / OWNER)
        if not isinstance(owner, dict) or owner.get("created_by") != CREATED_BY:
            out["foreign"].append(name)
            continue
        own.append((str(owner.get("date")), name, path, owner))
    for date, name, path, owner in sorted(own, reverse=True):
        usable = (date in sources and sources[date] and owner.get("source_backup_copy_id") == sources[date]
                  and not (to_root / date).exists())
        rec = _read_json(path / RECORD)
        if usable and out["resumable"] is None and isinstance(rec, dict) and rec.get("ok") is True and rec.get("date") == date \
                and (path / COPY_DIR).is_dir():
            try:                                            # an OSError here is the share's: it ends the run, nothing is removed
                store = Store(path / COPY_DIR)
                intact = store.copy_id == rec.get("copy_id") and not store.copy_binding_problem() and all(
                    not verify.check_seal(store, s, max_age_days=max_age_days) for s in (rec.get("verified") or {}))
            except (StoreError, ValueError):
                intact = False
            if intact:
                out["resumable"] = name
                continue
            (path / RECORD).unlink()                        # the record no longer holds: the copy is verified again
            rec = None
        if usable and out["candidate"] is None and rec is None and owner.get("state") != "VERIFY_FAILED" \
                and (path / COPY_DIR).is_dir():
            out["candidate"] = name
            continue
        _remove_tree(path, f"own staging leftover that cannot be carried on ({owner.get('pid')}@{owner.get('host')}, started "
                           f"{owner.get('started_utc')}, state {owner.get('state')}): its BACKUP copy is gone, the date exists, or it "
                           "failed", to_root, out["removed"])
    return out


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


def compare_with_source(source: Path, copy: Path, *, stop: Callable[[], str | None] | None = None,
                        ledger: "_FileLedger | None" = None) -> dict[str, Any]:
    """Whether a PRESERVATION copy holds exactly the payload of its BACKUP copy: the same files (copy state left out on both
    sides) with the same sizes, and every file that is not content-addressed with the same SHA-256 (catalogues, release files,
    registers: small). A content-addressed object is not hashed here: its name is its SHA-256 and it is hashed on this copy by the
    verification (:func:`_verify_copy`). With a ``ledger`` a file already read on this copy is not read again. ``problems`` empty
    = equal."""
    from .identity import sha256_file

    src, dst = _payload_listing(Path(source)), _payload_listing(Path(copy))
    problems = [f"{rel}: missing in the copy" for rel in sorted(set(src) - set(dst))]
    problems += [f"{rel}: in the copy, not in the BACKUP copy" for rel in sorted(set(dst) - set(src))]
    hashed = hashed_bytes = 0
    differing: list[str] = []
    try:
        for rel in sorted(set(src) & set(dst)):
            (spath, ssize, _), (dpath, dsize, dtime) = src[rel], dst[rel]
            if ssize != dsize:
                problems.append(f"{rel}: {dsize} bytes, the BACKUP copy has {ssize}")
                continue
            if _addressed(Path(rel)) is None:
                found = ledger.known(rel, dsize, dtime) if ledger else None
                if found is None:
                    if stop is not None:
                        reason = stop()
                        if reason:
                            return {"ok": False, "stopped": reason, "problems": problems[:20]}
                    found = sha256_file(dpath)
                    if ledger:
                        ledger.note(rel, dsize, dtime, found)
                hashed += 1
                hashed_bytes += dsize
                if found != sha256_file(spath):
                    differing.append(rel)
                    problems.append(f"{rel}: bytes differ from the BACKUP copy")
    finally:
        if ledger:
            ledger.flush()
    return {"ok": not problems, "differing": differing, "files": len(dst), "bytes": sum(v[1] for v in dst.values()), "hashed_files": hashed,
            "hashed_bytes": hashed_bytes, "addressed_files": sum(1 for rel in dst if _addressed(Path(rel))), "problems": problems[:20]}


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


def _continue_transfer(source: Path, copy_dir: Path, pacer: "_Pacer", *, again: tuple[str, ...] | list[str] = ()) -> dict[str, int]:
    """Carry on a transfer that was cut off, or repair it: copy what is missing, has another size or is named in ``again``, drop what
    the BACKUP copy does not have. The BACKUP copy is a verified copy that nobody writes: it is read without its writer lock. What is
    there is then compared byte for byte like any resumed copy."""
    src = _payload_listing(source)
    dst = _payload_listing(copy_dir) if copy_dir.is_dir() else {}
    files = nbytes = 0
    for rel in sorted(set(dst) - set(src)):
        os.chmod(dst[rel][0], 0o644)
        dst[rel][0].unlink()
    for rel, (path, size, _) in sorted(src.items()):
        if rel in dst and dst[rel][1] == size and rel not in again:
            continue
        target = copy_dir / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.exists():
            os.chmod(target, 0o644)
        pacer.copyfile(path, target)
        files += 1
        nbytes += size
    return {"files": files, "bytes": nbytes, "files_total": len(src), "bytes_total": sum(v[1] for v in src.values())}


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


def _verify_copy(source: Path, copy_dir: Path, *, stop: Callable[[], str | None], compare: bool,
                 seal_max_age_days: float, ledger: "_FileLedger | None" = None,
                 other_budget: Callable[[], Callable[[], str | None]] | None = None) -> dict[str, Any]:
    """The PRESERVATION copy's own verification (policy /2, CPD-0070), resumable. Three levels, never one for another:

    * ``file_fixity``: every payload file of the copy is the BACKUP copy's, read on this copy: files that are not content-addressed
      by comparison (``compare``), content-addressed objects by the fixity of a state's verification or, where no verified state
      binds them, by hashing them here against their name;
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

    if compare:
        cmp = compare_with_source(source, copy_dir, stop=stop, ledger=ledger)
        out["compare"] = {k: v for k, v in cmp.items() if k != "stopped"}
        if cmp.get("stopped"):
            return incomplete(cmp["stopped"])
        if not cmp["ok"]:
            return {**out, "outcome": "FAIL", "ok": False, "problems": cmp["problems"]}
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


def prune(root: Path, *, keep: int) -> dict[str, Any]:
    """Remove the verified preserved copies beyond the newest ``keep`` (by date). Never the newest, never while fewer than
    ``keep`` exist, never a directory holding more than the copy, its record and the owner marker."""
    root = Path(root)
    if keep < 1:
        raise ValueError("keep must be at least 1")
    seen = classify(root)
    verified = sorted(seen["verified"], reverse=True)
    removed: list[dict[str, Any]] = []
    kept_back: list[dict[str, str]] = []
    for name in verified[keep:]:
        dated = root / name
        extra = sorted(p.name for p in dated.iterdir() if p.name not in (COPY_DIR, RECORD, OWNER, LEDGER))
        if extra or (dated / COPY_DIR).is_symlink():
            kept_back.append({"dir": name, "why": f"holds more than the copy and its record: {extra[:5]}"})
            continue
        files, nbytes = _tree(dated)
        receipt = {"event": "remove", "at": utc_now(), "dir": name, "files": files, "bytes": nbytes,
                   "why": f"verified preserved copy beyond the newest {keep} verified copies (retention as D7); newest kept: {verified[:keep]}",
                   "record": read_record(dated)}
        try:
            shutil.rmtree(dated)
        except OSError as error:
            receipt.update(outcome="REMOVE_FAILED", error=f"{type(error).__name__}: {error}"[:300])
        else:
            receipt["outcome"] = "REMOVED"
        _append_log(root, receipt)
        removed.append({k: receipt[k] for k in ("dir", "files", "bytes", "outcome")})
    return {"verified": verified, "unverified": seen["unverified"], "staging": seen["staging"], "failed": seen["failed"],
            "foreign": seen["foreign"], "keep": keep, "removed": removed, "kept_back": kept_back}


# --- the run ---------------------------------------------------------------------------------------------------------------


def run_preserve(backup_root: Path | str, to_root: Path | str, *, keep: int = KEEP_DEFAULT,
                 hold: Callable[[], tuple[str, str] | None] | None = None, max_bytes_per_second: int | None = None,
                 max_minutes: float | None = None, require_other_volume: bool = True,
                 on_share_failure: Callable[[str], None] | None = None, on_share_success: Callable[[], None] | None = None,
                 token: str | None = None, sleep: Callable[[float], None] = time.sleep,
                 seal_max_age_days: float = SOURCE_SEAL_MAX_AGE_DAYS,
                 verify_max_minutes: float | None = None, refresh_days: float = REFRESH_DAYS,
                 stale_hours: float = B.STALE_HOURS_DEFAULT,
                 fixity_budget_seconds: float | None = protection.BUDGET_SECONDS_DEFAULT) -> dict[str, Any]:
    """One preserve run: the newest verified BACKUP copy goes to PRESERVATION unless that date is already preserved.
    Every answer states the age of the newest verified BACKUP copy (``newest_verified_backup``); one older than ``stale_hours``
    adds ``attention`` and makes :func:`exit_code` non-zero even for ``ALREADY_PRESERVED``.

    Policy /2 (CPD-0070). A copy is preserved when every file is byte-verified on it and every required state is verified on it
    (:func:`_verify_copy`); historical working states stay listed as not verified. ``verify_max_minutes`` is the budget for those
    historical states only (default: none); nothing else of the verification has a time budget. No new copy is made while the
    newest preserved copy holds the same releases and the same current corpus (:func:`protection_key`) and is younger than
    ``refresh_days``. A transfer or verification that was cut off is carried on, and finished before a newer date is begun.

    ``outcome``: ``PRESERVED`` (a new verified copy), ``ALREADY_PRESERVED`` (nothing copied), ``NO_VERIFIED_BACKUP``,
    ``SOURCE_NOT_INTACT`` (the BACKUP copy no longer matches its record: nothing copied), ``SCHEDULED_PAUSE`` /
    ``DEFERRED_RESOURCE_PRIORITY`` / ``DEFERRED_SHARE_UNAVAILABLE`` (the hold: the share is not touched), ``STOPPED_HELD`` /
    ``STOPPED_TIME_BUDGET`` (the transfer stopped between files, or the verification between objects, with ``resumable``: the
    staging is kept with what was done and the next run carries on), ``SHARE_UNAVAILABLE``, ``BLOCKED_ACTIVE``
    (another run), ``BLOCKED_LOCK`` (the BACKUP copy's writer lock is held), ``BLOCKED_UNRECORDED_PRESENT`` (the date's directory
    exists without a record: left for a person), ``BLOCKED_FAILED_PRESENT`` (a copy of this date failed its verification earlier:
    kept as ``.failed-*`` for a person), ``VERIFY_FAILED``, ``COPY_FAILED``. Every outcome but the first two leaves the verified
    BACKUP copy as a PENDING PROTECTION JOB (``preserve_state.json``): D: only until a run ends ``PRESERVED``."""
    from . import copying

    if keep < 1:
        raise ValueError("keep must be at least 1")
    backup_root, to_root = Path(backup_root), Path(to_root)
    if not backup_root.is_dir():
        raise StoreError(f"{backup_root}: the BACKUP root does not exist")
    a, b = Path(os.path.abspath(backup_root)), Path(os.path.abspath(to_root))
    if a == b or a in b.parents or b in a.parents:
        raise StoreError(f"{to_root} and {backup_root} lie in one another: the PRESERVATION copy must be a separate place")
    result: dict[str, Any] = {"event": "preserve", "at": utc_now(), "backup_root": str(backup_root), "to_root": str(to_root)}
    state: dict[str, Any] = {"source": None, "share": False}

    def finish(outcome: str, **extra) -> dict[str, Any]:
        result.update(outcome=outcome, **extra)
        # 2026-12-22: "already preserved" says nothing about how old the newest verified BACKUP copy is -- the daily backup may
        # have stopped finishing days ago. The age is part of every answer and a copy older than the limit is an attention item.
        newest = backups_newest(backup_root, stale_hours=stale_hours)
        result["newest_verified_backup"] = newest
        if newest["stale"]:
            result["attention"] = [newest["attention"]]
        if fixity_budget_seconds:
            # 2026-12-22 (CSD-3): the protection copies were verified once and never read again. A small bounded fixity rotation of
            # each, through verify's own evidence; a share that does not answer is a recorded skip, never a failure of this run
            rotation = _rotate_copies(backup_root, to_root, outcome, result, state["share"], fixity_budget_seconds)
            result["protection_rotation"] = rotation
            if rotation.get("attention"):
                result["attention"] = [*result.get("attention", []), *rotation["attention"]]
        _note_state(backup_root, result, state["source"])
        line = {k: v for k, v in result.items() if k != "copy"} | {"copy_ok": (result.get("copy") or {}).get("ok")}
        try:
            _append_log(backup_root, line)
        except OSError:
            pass
        if state["share"]:
            try:
                _append_log(to_root, line)
            except OSError:
                pass
        return result

    candidates = verified_backups(backup_root, lasting=False)
    if B.read_record(backup_root / B.LASTING):
        raise StoreError(f"{backup_root / B.LASTING} is the verified lasting copy: no further full copy goes to PRESERVATION (CPD-0089); "
                         "run `preserve --lasting`")
    if not candidates:
        return finish("NO_VERIFIED_BACKUP", blocker=f"{backup_root} holds no verified BACKUP copy (BACKUP_VERIFIED.json): nothing to preserve")
    date, brec = candidates[0]
    state["source"] = candidates[0]
    source_dir = backup_root / date
    result.update(date=date, source=str(source_dir / COPY_DIR), source_backup_copy_id=brec.get("copy_id"),
                  source_backup_verified_at=brec.get("at"))
    problems = check_source(source_dir, brec, max_age_days=seal_max_age_days)
    if problems:
        return finish("SOURCE_NOT_INTACT", blocker=f"the BACKUP copy {source_dir / COPY_DIR} does not match its verified record: nothing "
                      f"transferred; {problems[:5]}", problems=problems)
    last = read_state(backup_root).get("last_preserved") or {}
    known = last.get("date") == date and last.get("backup_copy_id") == brec.get("copy_id")
    newest_date, newest = date, brec
    key = None

    def covered_by(record: Mapping[str, Any]) -> bool:
        """``record`` (a preserved copy) holds what the newest BACKUP copy would protect, and is young enough."""
        nonlocal key
        at = _instant(record.get("at"))
        rotation = (protection.read_status(backup_root).get("copies") or {}).get("PRESERVATION") or {}
        if rotation.get("copy_id") == (record.get("copy_id") or record.get("preserved_copy_id")) and \
                (rotation.get("result") == "FAIL" or rotation.get("damaged")):
            return False
        if not record.get("protection_key") or at is None or (_now() - at).total_seconds() > refresh_days * 86400:
            return False
        if key is None:
            key = protection_key(backup_root / newest_date / COPY_DIR)
        return record["protection_key"] == key

    def covered(record: Mapping[str, Any], basis: str) -> dict[str, Any]:
        return {"date": newest_date, "backup_copy_id": newest.get("copy_id"), "preserved_date": record.get("date"), "basis": basis,
                "not_on_preservation": "history only: working states, decision and exclusion rows newer than the preserved copy"}

    held = hold() if hold is not None else None
    if held:
        if known:                                          # nothing to transfer, nothing to touch: the local record answers
            return finish("ALREADY_PRESERVED", basis="local record (preserve_state.json); the share was not contacted", preserved=last,
                          note=f"retention not run now: {held[0]}: {held[1]}")
        if last.get("date") and covered_by(last):
            return finish("ALREADY_PRESERVED", basis="local record (preserve_state.json); the share was not contacted", preserved=last,
                          covered=covered(last, "local record"), note=f"retention not run now: {held[0]}: {held[1]}")
        return finish(held[0], reason=held[1], blocker=f"{held[0]}: {held[1]}; the share is not touched, the copy stays a pending job")

    lock: dict[str, Any] | None = None
    try:
        try:
            if not to_root.parent.is_dir():
                raise OSError(f"{to_root.parent}: the PRESERVATION root's parent is unreachable")
            to_root.mkdir(exist_ok=True)
            if require_other_volume and os.stat(to_root).st_dev == os.stat(backup_root).st_dev:
                return finish("REFUSED", blocker=f"{to_root} is on the volume of the BACKUP copy: that is no second copy")
            state["share"] = True
            lock = _acquire_lock(to_root)
            seen = classify(to_root)
            sources = {d: r.get("copy_id") for d, r in candidates}
            staging = _handle_staging(to_root, seen["staging"], sources=sources, max_age_days=seal_max_age_days)
            result["staging"] = staging
            if on_share_success:
                on_share_success()
            begun = staging["resumable"] or staging["candidate"]
            if begun:                                      # what was begun is finished before a newer date is started
                date = str((_read_json(to_root / begun / OWNER) or {}).get("date"))
                brec = dict(candidates)[date]
                if date != newest_date:
                    state["source"] = (date, brec)
                    source_dir = backup_root / date
                    result.update(date=date, source=str(source_dir / COPY_DIR), source_backup_copy_id=brec.get("copy_id"),
                                  source_backup_verified_at=brec.get("at"), newer_backup_waits=newest_date)
                    problems = check_source(source_dir, brec, max_age_days=seal_max_age_days)
                    if problems:
                        return finish("SOURCE_NOT_INTACT", blocker=f"the BACKUP copy {source_dir / COPY_DIR} does not match its verified "
                                      f"record: nothing transferred; {problems[:5]}", problems=problems)
            dated = to_root / date
            record = read_record(dated)
            if record:
                retention = prune(to_root, keep=keep)
                return finish("ALREADY_PRESERVED", basis="PRESERVE_VERIFIED.json on PRESERVATION", retention=retention,
                              source_copy_matches=record.get("source_backup_copy_id") == brec.get("copy_id"),
                              preserved=_preserved(record))
            if not begun and seen["verified"]:
                latest = read_record(to_root / max(seen["verified"])) or {}
                if covered_by(latest):
                    retention = prune(to_root, keep=keep)
                    return finish("ALREADY_PRESERVED", basis="PRESERVE_VERIFIED.json on PRESERVATION: the same releases and the same "
                                  "current corpus", retention=retention, preserved=_preserved(latest),
                                  covered=covered(latest, "PRESERVE_VERIFIED.json on PRESERVATION"))
            if dated.exists():
                return finish("BLOCKED_UNRECORDED_PRESENT", blocker=f"{dated} exists without a verification record: left in place "
                              "for a person, never overwritten; no transfer of this date")
            if any(n.startswith(f"{FAILED_PREFIX}{date}-") for n in seen["failed"]):
                return finish("BLOCKED_FAILED_PRESENT", blocker=f"a transfer of {date} failed its verification earlier "
                              f"({[n for n in seen['failed'] if n.startswith(FAILED_PREFIX + date)]}): kept for a person; "
                              "no further transfer of this date")
            if staging["resumable"]:
                path = to_root / staging["resumable"]
                rec = _read_json(path / RECORD)
                os.rename(path, dated)
                retention = prune(to_root, keep=keep)
                return finish("PRESERVED", resumed_from=staging["resumable"], retention=retention,
                              note="an interrupted run had already verified this copy: promoted by one rename, no second transfer",
                              preserved=_preserved(rec))

            source_dir = backup_root / date
            vstop = _VerifyStop(hold, None)
            pacer = _Pacer(hold, max_bytes_per_second, max_minutes, sleep)

            def stopped_transfer(stop: Stopped, stage: Path, owner: dict[str, Any]) -> dict[str, Any]:
                _write_json_atomic(stage / OWNER, {**owner, "state": "COPYING", "stopped_utc": utc_now(), "stopped": stop.reason})
                return finish(stop.outcome, reason=stop.reason, staging_left=stage.name, resumable=True,
                              blocker=f"{stop.outcome}: {stop.reason}; the partial copy is kept and the next run carries on, "
                                      "the copy stays a pending job", transferred={"files": pacer.files, "bytes": pacer.bytes})

            resume = None
            if staging["candidate"]:                       # a transfer of this date left by an earlier run: its bytes decide
                path = to_root / staging["candidate"]
                owner = _read_json(path / OWNER) or {}
                if owner.get("state") == "COPYING":
                    try:
                        result["transfer"] = {**_continue_transfer(source_dir / COPY_DIR, path / COPY_DIR, pacer),
                                              "resumed_from": path.name}
                    except Stopped as stop:
                        return stopped_transfer(stop, path, owner)
                    owner = {**owner, "state": "VERIFYING"}
                    _write_json_atomic(path / OWNER, owner)
                ledger = _FileLedger(path / LEDGER, seal_max_age_days)
                cmp = compare_with_source(source_dir / COPY_DIR, path / COPY_DIR, stop=vstop, ledger=ledger)
                result["resume_check"] = {k: v for k, v in cmp.items() if k != "stopped"}
                if cmp.get("stopped"):
                    return finish(vstop.outcome or "STOPPED_HELD", reason=cmp["stopped"], staging_left=path.name, resumable=True,
                                  blocker=f"{cmp['stopped']}; what was compared is kept: the next run carries on")
                if not cmp["ok"]:                          # repair what differs; nothing that is right is copied again
                    try:
                        result["repair"] = {**_continue_transfer(source_dir / COPY_DIR, path / COPY_DIR, pacer, again=cmp["differing"]),
                                            "problems": cmp["problems"][:5]}
                    except Stopped as stop:
                        return stopped_transfer(stop, path, owner)
                    ledger = _FileLedger(path / LEDGER, seal_max_age_days)
                    for rel in cmp["differing"]:
                        ledger.rows.pop(rel, None)
                    cmp = compare_with_source(source_dir / COPY_DIR, path / COPY_DIR, stop=vstop, ledger=ledger)
                    result["resume_check"] = {k: v for k, v in cmp.items() if k != "stopped"}
                    if cmp.get("stopped"):
                        return finish(vstop.outcome or "STOPPED_HELD", reason=cmp["stopped"], staging_left=path.name, resumable=True,
                                      blocker=f"{cmp['stopped']}; what was compared is kept: the next run carries on")
                    if not cmp["ok"]:
                        return finish("COPY_FAILED", blocker=f"the repaired copy still differs from the BACKUP copy: {cmp['problems'][:3]}; "
                                      "kept for a person", staging_left=path.name)
                resume = staging["candidate"]

            if resume:
                stage = to_root / resume
                tok = resume[len(f"{STAGING_PREFIX}{date}-"):]
                owner = _read_json(stage / OWNER) or {}
                copied = {"files_copied": cmp["files"], "bytes_copied": cmp["bytes"], "resumed_from": resume,
                          "note": "the payload of an earlier transfer, proven equal to the BACKUP copy: not copied again"}
                result.setdefault("transfer", {"files": 0, "bytes": 0, "resumed_from": resume})
            else:
                tok = token or uuid.uuid4().hex[:8]
                stage = to_root / f"{STAGING_PREFIX}{date}-{tok}"
                stage.mkdir()
                owner = {"created_by": CREATED_BY, "date": date, "source_backup_copy_id": brec.get("copy_id"), "started_utc": utc_now(),
                         "state": "COPYING", **{k: lock[k] for k in ("pid", "host", "process_started")}}
                _write_json_atomic(stage / OWNER, owner)
                _clear_dead_writer_lock(source_dir / COPY_DIR)
                real_shutil, copying.shutil = copying.shutil, types.SimpleNamespace(copyfile=pacer.copyfile)
                try:
                    try:
                        copied = copying.copy_store(source_dir / COPY_DIR, stage / COPY_DIR, verify_copy=False)
                    finally:
                        copying.shutil = real_shutil
                except Stopped as stop:
                    return stopped_transfer(stop, stage, owner)
                except StoreError as error:
                    _remove_tree(stage, f"copy did not complete: {str(error)[:120]}", to_root, result.setdefault("cleanup", []))
                    if "another writer holds the store" in str(error):
                        return finish("BLOCKED_LOCK", blocker=str(error)[:300])
                    return finish("COPY_FAILED", blocker=f"{type(error).__name__}: {str(error)[:300]}")
                except OSError as error:                   # the share went away mid-copy: the gate backs off, the next run carries on
                    if on_share_failure:
                        on_share_failure(f"csd preserve: {type(error).__name__}: {error}")
                    return finish("COPY_FAILED", blocker=f"{type(error).__name__}: {str(error)[:300]}", staging_left=stage.name)
                copied = {k: v for k, v in copied.items() if k not in ("verified", "ok", "note")}
                result["transfer"] = {"files": pacer.files, "bytes": pacer.bytes, "paced_seconds": round(pacer.slept, 1),
                                      "max_bytes_per_second": max_bytes_per_second, "max_minutes": max_minutes}
            # the copy is whole: from here on an interruption leaves a staging that the next run verifies, never copies again
            owner = {**owner, "state": "VERIFYING", "verify_started_utc": utc_now(), "verify_attempts": int(owner.get("verify_attempts") or 0) + 1,
                     "verifying_run": {k: lock[k] for k in ("pid", "host", "process_started")}}
            _write_json_atomic(stage / OWNER, owner)
            ver = _verify_copy(source_dir / COPY_DIR, stage / COPY_DIR, stop=vstop, compare=not resume,
                               seal_max_age_days=seal_max_age_days, ledger=_FileLedger(stage / LEDGER, seal_max_age_days),
                               other_budget=(lambda: _VerifyStop(hold, verify_max_minutes)) if verify_max_minutes else None)
            result["verification"] = ver
            result["copy"] = {**copied, "ok": ver.get("ok"), "copy_id": ver.get("copy_id")}
            if ver.get("outcome") == "INCOMPLETE":
                outcome = vstop.outcome or "STOPPED_TIME_BUDGET"
                _write_json_atomic(stage / OWNER, {**owner, "state": "VERIFY_STOPPED", "stopped_utc": utc_now(), "stopped": ver.get("stopped")})
                return finish(outcome, reason=ver.get("stopped"), staging_left=stage.name, resumable=True,
                              blocker=f"{outcome}: {ver.get('stopped')}; the copy is on the share and its verification so far is kept: "
                                      "the next run continues it without copying again; the copy stays a pending job")
            copy_id = ver.get("copy_id")
            if not ver.get("ok") or not copy_id or copy_id == brec.get("copy_id"):
                _write_json_atomic(stage / OWNER, {**owner, "state": "VERIFY_FAILED", "failed_utc": utc_now()})
                failed = to_root / f"{FAILED_PREFIX}{date}-{tok}"
                os.rename(stage, failed)
                return finish("VERIFY_FAILED", blocker=f"the PRESERVATION copy {failed / COPY_DIR} did not verify "
                              f"(outcome {ver.get('outcome')}, {(ver.get('problems') or [])[:3]}, own copy id {copy_id}, BACKUP copy id "
                              f"{brec.get('copy_id')}): kept as {failed.name} for a person, no record")
            record = {"created_by": CREATED_BY, "date": date, "at": utc_now(), "ok": True, "source": str(source_dir / COPY_DIR),
                      "source_backup_copy_id": brec.get("copy_id"), "source_backup_verified_at": brec.get("at"),
                      "source_backup_record": B.RECORD, "copy": COPY_DIR, "copy_id": copy_id, "policy": POLICY,
                      "file_fixity": ver["levels"]["file_fixity"], "required_states": ver["levels"]["required_states"],
                      "other_states": ver["levels"]["other_states"],
                      "verification_complete": not ver["levels"]["other_states"]["not_verified"],
                      "protection_key": protection_key(source_dir / COPY_DIR),
                      "files_copied": copied.get("files_copied"), "bytes_copied": copied.get("bytes_copied"), "verified": ver["states"],
                      "verification": {"mode": ver["mode"], "compare": ver.get("compare") or result.get("resume_check"),
                                       "objects": ver.get("objects"), "attempts": owner["verify_attempts"],
                                       **({"resumed_from": resume} if resume else {})},
                      "local_first": True, "built_from": "the verified BACKUP copy, not the working store",
                      "share_reads": "the verification of this copy only", "host": lock["host"], "pid": lock["pid"]}
            _write_json_atomic(stage / RECORD, record)       # beside the verified copy, before the one rename: the directory appears whole
            _write_json_atomic(stage / OWNER, {**owner, "state": "VERIFIED", "verified_utc": record["at"]})
            os.rename(stage, dated)
            retention = prune(to_root, keep=keep)
            return finish("PRESERVED", record=record, retention=retention, **({"resumed_verification_of": resume} if resume else {}),
                          preserved=_preserved(record))
        except Busy as error:
            return finish("BLOCKED_ACTIVE", blocker=str(error)[:400])
        except OSError as error:
            if on_share_failure:
                on_share_failure(f"csd preserve: {type(error).__name__}: {error}")
            return finish("SHARE_UNAVAILABLE", blocker=f"{type(error).__name__}: {str(error)[:300]}; the share gate backs off, the copy stays a pending job")
    finally:
        if lock is not None:
            _release_lock(to_root, lock)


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
    cover = local.get("covered") if isinstance(local.get("covered"), dict) else {}
    through = max(filter(None, (newest_p, cover.get("date") if cover.get("preserved_date") in preserved else None)), default=None)
    pending = [(d, r) for d, r in backups if through is None or d > through]
    if backups and backups[0][0] == B.LASTING:               # one copy: what counts is whether PRESERVATION holds the same content
        from . import lasting

        since = lasting.pending_since(backups[0][1], last or {})
        pending = [(B.LASTING, {**backups[0][1], "at": since})] if since else []
    if through and through != newest_p:
        out["covered_without_a_new_copy"] = cover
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

__all__ = ["run_preserve", "status", "prune", "classify", "read_record", "check_source", "verified_backups", "share_hold", "budgets",
           "parse_window", "default_protection_windows", "read_state", "RECORD", "LOG", "STATE", "OWNER", "LOCK", "EXIT_CODES", "STATUS_EXIT",
           "exit_code", "status_exit", "backups_newest",
           "KEEP_DEFAULT", "POLICY", "LEDGER", "REFRESH_DAYS", "protection_key", "BACKLOG_HOURS_DEFAULT", "compare_with_source"]
