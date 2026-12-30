"""The daily controlled backup of a CSD store (activation decision D7): one verified copy a day into a dated directory of the
backup root, and a bounded number of verified copies kept.

    <root>/<YYYY-MM-DD>/store                  the copy, made by ``copying.copy_store`` (which verifies it in full)
    <root>/<YYYY-MM-DD>/BACKUP_VERIFIED.json   the durable proof, written once the required states passed and updated while the
                                               others are verified (``backup_verify``, CPD-0079)
    <root>/backup_log.jsonl                    one JSON line per run and per removal (append-only)

``copy_store`` itself leaves no durable proof outside the copy: its verdict is its return value (``ok``); the copy's own
``COPY_ID``/``EVIDENCE.jsonl``/``seals`` are written by ``verify`` on the copy whatever the outcome. So this module writes
``BACKUP_VERIFIED.json`` beside the copy (outside the copied store) only when the required states passed and nothing failed. A dated directory
without it -- an interrupted copy, a failed verification -- is never counted, never reused and never removed: it stays for a
person and is reported.

Retention (counts, never an age; ``backup_retention``, CPD-0087): after a run, the newest ``keep_daily`` verified copies and the
newest older one of each of the ``keep_weekly`` most recent ISO weeks stay (``keep N`` is N daily, no weekly). A copy beyond that is
removed only if it holds nothing and supports nothing that the retained copies do not -- never a directory whose name is not a
date, which this module did not record as verified, or which holds anything besides ``store`` and the record. A removal is a
controlled deletion of a directory this module created, receipted in ``backup_log.jsonl`` (what, bytes, why). This is the CSD
store's backup copy, not a preservation object: the source store is never touched apart from ``copy_store``'s writer lock.
Nothing is pruned when the store lost a state or a file an earlier copy holds (``STATES_MISSING``, ``FILES_MISSING``).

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

from .store import Store, StoreError, utc_now

RECORD = "BACKUP_VERIFIED.json"
STARTED = "BACKUP_STARTED.json"          # 2026-12-22: written into the dated directory BEFORE the copy; names the process
LOG = "backup_log.jsonl"
COPY_DIR = "store"
LASTING = "lasting"                      # the one supplemented copy (``lasting``, CPD-0089); once it is verified, no dated copy is made
CREATED_BY = "csd_press backup"
KEEP_DEFAULT = 7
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
    interrupted copy or a failed verification, for a person), ``removing`` (what an unfinished removal left), ``foreign``
    (anything else, never touched). The log is not listed."""
    from .backup_retention import REMOVING_PREFIX

    out: dict[str, list[str]] = {"verified": [], "unverified": [], "removing": [], "foreign": []}
    for p in sorted(Path(root).iterdir()):
        if p.name == LOG:
            continue
        if p.is_dir() and not p.is_symlink() and _is_date_name(p.name):
            out["verified" if read_record(p) else "unverified"].append(p.name)
        elif p.is_dir() and not p.is_symlink() and p.name.startswith(REMOVING_PREFIX) and _is_date_name(p.name[len(REMOVING_PREFIX):]):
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
                             "PRESERVATION in which nothing is deleted by a tool, verified against its baseline): the CSD "
                             "copies, which this module prunes, need a root of their own")


def status(root: Path | str, *, now: _dt.datetime | None = None, stale_hours: float = STALE_HOURS_DEFAULT) -> dict[str, Any]:
    """Where the daily backup stands: the newest verified copy and its AGE (a copy older than ``stale_hours`` is an attention
    item), the unverified directories and which of them this module could clear. Local reads only."""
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
    if last.get("states_missing"):
        out["attention"].append(f"STATES_MISSING: {last.get('states_missing_count')} state(s), e.g. {last['states_missing'][0]}")
    if last.get("files_missing"):
        out["attention"].append(f"FILES_MISSING: {last.get('files_missing_count')} file(s), e.g. {last['files_missing'][0]}")
    if last.get("copy_altered"):
        out["attention"].append(f"COPY_ALTERED: {last['copy_altered']}")
    if seen["removing"]:
        out["attention"].append(f"REMOVAL_INCOMPLETE: {seen['removing']} (left by an interrupted or failed removal; not copies)")
    failed = [r["dir"] for r in (last.get("retention") or {}).get("removed") or [] if r.get("outcome") == "REMOVE_FAILED"]
    if failed:
        out["attention"].append(f"REMOVE_FAILED: {failed} could not be removed; the copies are whole")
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


def prune(root: Path, *, today: str, keep: int | None = None, keep_daily: int | None = None, keep_weekly: int = 0,
          now: _dt.datetime | None = None, listings: Any = None) -> dict[str, Any]:
    """Apply the retention rule (``backup_retention``, CPD-0087): finish what an earlier removal left, then remove the verified
    copies the plan releases. ``keep`` alone is ``keep`` daily copies and no weekly one. ``kept_back``: the copies beyond the
    rule's numbers that were held, each with why."""
    from . import backup_retention as BR

    root = Path(root)
    if keep_daily is None:
        keep_daily = keep
    if keep_daily is None or keep_daily < 1:
        raise ValueError("keep must be at least 1")
    listings = listings or BR.Listings(root)
    finished = BR.finish_removals(root, listings)
    planned = BR.plan(root, keep_daily=keep_daily, keep_weekly=keep_weekly, today=today, now=now, listings=listings)
    seen = classify(root)
    verified = sorted(seen["verified"], reverse=True)
    removed = list(finished["removed"])
    for row in sorted((r for r in planned["copies"] if r["verdict"] == "REMOVE"), key=lambda r: r["dir"]):
        rule = (f"verified copy beyond the newest {keep_daily} daily and {keep_weekly} weekly verified copies (D7 retention, "
                f"CPD-0087); {row['why']}; newest kept: {verified[:3]}")
        removed.append(BR.remove_copy(root, row["dir"], why=rule))
    return {"verified": verified, "unverified": seen["unverified"], "foreign": seen["foreign"], "keep_daily": keep_daily,
            "keep_weekly": keep_weekly, "removed": removed,
            "kept_back": [{"dir": r["dir"], "why": r["why"]} for r in planned["copies"] if r["class"] == "protected"],
            "weekly": [r["dir"] for r in planned["copies"] if r["class"] == "weekly"],
            "removal_left": finished["left"]}


def missing_states(root: Path, dated: Path, store: Path | str) -> list[str]:
    """The states that SHOULD be in the copy of ``dated`` and are not. Expected: every release the copy's registry records, and
    every state any verified copy of this root has named -- less the states the live store's retirement journal retired. The
    second source also catches a registry that lost its tail together with the state directory. The verification itself only
    looks at the states that are there."""
    from . import release, retention

    copy = Store(dated / COPY_DIR)
    expected = set(release.recorded_manifests(copy))
    for name in classify(root)["verified"]:
        record = read_record(root / name) or {}
        expected.update(record.get("verified") or ())
        expected.update(record.get("carried") or ())
        expected.update(x["state"] for x in record.get("not_verified") or ())
    retired: set[str] = set()
    for event in retention.journal(store):
        if event["event"] == "STATE_RETIRED":
            retired.add(event["state"])
        elif event["event"] == "STATE_RESTORED":
            retired.discard(event["state"])
    return sorted(expected - retired - set(copy.states()))


def _altered(dated: Path, record: dict[str, Any]) -> str | None:
    """Why a copy verified earlier is no longer the copy its record describes (files or bytes; nothing is re-hashed)."""
    from . import copying

    store_dir = dated / COPY_DIR
    files = nbytes = 0
    for p in store_dir.rglob("*"):
        if p.is_file() and not p.is_symlink() and not copying._is_copy_state(p.relative_to(store_dir)):
            files += 1
            nbytes += p.stat().st_size
    for what, now, then in (("files", files, record.get("files_copied")), ("bytes", nbytes, record.get("bytes_copied"))):
        if isinstance(then, int) and now != then:
            return f"the copy {store_dir} holds {now} {what}, the verified copy had {then}: altered since, nothing is pruned"
    return None


def run_backup(store: Path | str, root: Path | str, *, keep: int = KEEP_DEFAULT, today: str | None = None,
               verify_budget_seconds: float | None = VERIFY_BUDGET_SECONDS_DEFAULT,
               reverify_days: float | None = None, now: _dt.datetime | None = None, keep_daily: int | None = None,
               keep_weekly: int = 0) -> dict[str, Any]:
    """One daily backup run. Retention: ``keep_daily`` and ``keep_weekly`` (CPD-0087), or ``keep`` alone (that many daily copies). ``outcome``: ``COPIED`` (a new verified copy), ``RESUMED`` (today's copy existed with states not yet
    verified; their verification was continued), ``ALREADY_VERIFIED`` (today's copy is completely verified; no copy),
    ``STATES_MISSING`` / ``FILES_MISSING`` (copied and verified, but the store lost a state or a file that an earlier copy holds:
    nothing pruned), ``VERIFY_FAILED`` (copied, not verified: no record, nothing pruned), ``COPY_FAILED`` (the copy raised; what it wrote stays,
    without a record), ``BLOCKED_ACTIVE`` (today's copy is being verified by another run), ``BLOCKED_LOCK`` (the store's writer
    lock is held: nothing copied), ``BLOCKED_UNVERIFIED_PRESENT`` (today's directory holds a copy without a record: left for a person).

    The run first writes a STARTED record (pid, host, process start) into the log and a marker into the dated directory; a later
    run clears an unverified directory only if that marker proves this module made it and died there (:func:`clear_interrupted`).
    The verification is incremental and resumable (``backup_verify``, CPD-0079): ``verify_budget_seconds`` bounds its time beyond
    the release, base and head states; ``reverify_days`` is the longest a state is carried without its own full verification; the
    record names the states verified on the copy, the states carried and the states not verified."""
    from . import backup_verify, copying

    if keep_daily is None:
        if keep < 1:
            raise ValueError("keep must be at least 1")
        if keep_weekly:
            raise ValueError("keep_weekly goes with keep_daily")
    elif keep_daily < 1 or keep_weekly < 0:
        raise ValueError("keep_daily must be at least 1 and keep_weekly at least 0")
    reverify_days = backup_verify.REVERIFY_DAYS_DEFAULT if reverify_days is None else float(reverify_days)
    if reverify_days < 1:
        raise ValueError("reverify_days must be at least 1")
    root = Path(root)
    usable_root(root)
    if read_record(root / LASTING):
        raise StoreError(f"{root / LASTING} is the verified lasting copy: no further full copy is made (CPD-0089); run `backup --lasting`")
    root.mkdir(exist_ok=True)
    today = today or _dt.datetime.now().astimezone().date().isoformat()
    if not _is_date_name(today):
        raise ValueError(f"{today!r} is not a date")
    dated = root / today
    result: dict[str, Any] = {"event": "backup", "at": utc_now(), "date": today, "store": str(store), "root": str(root)}

    def finish(outcome: str, *, do_prune: bool, **extra) -> dict[str, Any]:
        result.update(outcome=outcome, **extra)
        listings = None
        if do_prune and outcome == "ALREADY_VERIFIED":           # nothing was copied: is today's copy still what was verified?
            altered = _altered(dated, result.get("record") or {})
            if altered:
                result.update(copy_altered=altered, blocker=altered)
                do_prune = False
        if do_prune:                                             # a good copy of what is THERE: is everything there?
            from . import backup_retention, retention

            listings = backup_retention.Listings(root)
            try:
                missing = missing_states(root, dated, store)
            except (StoreError, OSError, ValueError, KeyError) as error:
                missing = [f"the expected states cannot be read: {type(error).__name__}: {str(error)[:200]}"]
            try:
                retired: set[str] = set()
                for event in retention.journal(store):
                    if event["event"] == "STATE_RETIRED":
                        retired.add(event["state"])
                    elif event["event"] == "STATE_RESTORED":
                        retired.discard(event["state"])
                lost = backup_retention.lost_files(root, dated, retired, listings)
            except (StoreError, OSError, ValueError, KeyError) as error:
                lost = [f"the expected files cannot be compared: {type(error).__name__}: {str(error)[:200]}"]
            if missing:                                          # an older copy may hold the only remainder: prune nothing
                result.update(outcome="STATES_MISSING", states_missing=missing[:50], states_missing_count=len(missing),
                              blocker=f"{len(missing)} state(s) recorded or copied before are not in the store, e.g. {missing[0]}")
                do_prune = False
            if lost:
                result.update(files_missing=lost[:50], files_missing_count=len(lost))
                if do_prune:
                    result.update(outcome="FILES_MISSING",
                                  blocker=f"{len(lost)} file(s) an earlier copy holds are missing or changed, e.g. {lost[0]}")
                    do_prune = False
        if do_prune:
            result["retention"] = prune(root, keep=keep, keep_daily=keep_daily, keep_weekly=keep_weekly, today=today, now=now,
                                        listings=listings)
        else:
            why = "of an altered copy" if result.get("copy_altered") else f"after {result['outcome']}"
            result["retention"] = {"skipped": f"nothing is pruned {why}", **classify(root)}
        _append_log(root, {k: v for k, v in result.items() if k != "copy"} | {"copy_ok": (result.get("copy") or {}).get("ok")})
        return result

    def write_record(rec: dict[str, Any]) -> None:
        tmp = dated / (RECORD + ".tmp")
        with open(tmp, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(json.dumps(rec, indent=1, sort_keys=True) + "\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp, dated / RECORD)

    def verify(head: dict[str, Any], previous: dict[str, Any] | None) -> dict[str, Any]:
        def retract() -> None:
            if (dated / RECORD).is_file():
                os.replace(dated / RECORD, dated / RETRACTED)

        out = backup_verify.verify_copy(root, dated, budget_seconds=verify_budget_seconds, reverify_days=reverify_days,
                                        publish=lambda fields: write_record({**head, **fields}), retract=retract,
                                        previous=previous, now=now)
        if not out["ok"]:
            retract()
        return out

    from .lock_recovery import judge, own_lock_fields, this_host

    def mark_started() -> dict[str, Any]:
        started = {"created_by": CREATED_BY, "date": today, "at": utc_now(), "store": str(store), **own_lock_fields()}
        _write_marker(dated, started)                            # a killed run leaves this: its owner can be proven dead
        return started

    already = read_record(dated)
    if already:
        if already.get("verification_complete", True):
            return finish("ALREADY_VERIFIED", do_prune=True, record=already)
        refused = _resume_problem(dated, already)
        if refused:
            return finish("ALREADY_VERIFIED", do_prune=True, record=already, resume_refused=refused[:300])
        marker = read_started(dated)
        if marker and not marker.get("ended"):                   # a run may still be writing this copy's evidence
            orphaned, why = judge(marker, host=this_host())
            if not orphaned:
                return finish("BLOCKED_ACTIVE", do_prune=False,
                              blocker=f"another run is verifying {dated} (or cannot be proven dead: {why}): not continued now")
        _append_log(root, {"event": "backup_resumed", **mark_started()})
        try:
            out = verify({**already, "verification_resumed_at": utc_now()}, already)
        except (StoreError, OSError) as error:                   # what was published stays: it claims only what was verified
            _end_marker(dated, "RESUME_INTERRUPTED")
            return finish("COPY_FAILED", do_prune=False, blocker=f"{type(error).__name__}: {str(error)[:300]}")
        except BaseException:
            _end_marker(dated, "INTERRUPTED")
            raise
        result["copy"] = out
        if not out["ok"]:
            _end_marker(dated, "VERIFY_FAILED")
            return finish("VERIFY_FAILED", do_prune=False,
                          blocker=f"the copy {dated / COPY_DIR} did not verify on resume: no record, left in place for a person")
        _end_marker(dated, "RESUMED")
        return finish("RESUMED", do_prune=True, record=read_record(dated))
    cleanup = clear_interrupted(root)                            # only what this module provably made and abandoned
    if cleanup["removed"] or cleanup["kept"]:
        result["interrupted_copies"] = cleanup
    if dated.exists() and (not dated.is_dir() or any(dated.iterdir())):
        return finish("BLOCKED_UNVERIFIED_PRESENT", do_prune=False,
                      blocker=f"{dated} exists without a verification record (an interrupted copy or a failed verification): "
                              "left in place for a person; no further copy today")
    dated.mkdir(exist_ok=True)
    _append_log(root, {"event": "backup_started", **mark_started()})

    def discard_marker_only() -> None:
        if dated.exists() and sorted(p.name for p in dated.iterdir()) == [STARTED]:
            (dated / STARTED).unlink()
            dated.rmdir()                                        # the directory this run just made, nothing copied

    try:
        copied = copying.copy_store(store, dated / COPY_DIR, verify_copy=False)
        head = {"created_by": CREATED_BY, "date": today, "at": utc_now(), "ok": True, "source": str(store), "copy": COPY_DIR,
                "files_copied": copied.get("files_copied"), "bytes_copied": copied.get("bytes_copied")}
        out = verify(head, None)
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
    except BaseException:                                        # a published record stays usable and resumable
        if (dated / RECORD).is_file():
            _end_marker(dated, "INTERRUPTED")
        raise
    result["copy"] = {**{k: v for k, v in copied.items() if k not in ("verified", "ok", "note")}, **out}
    if not out["ok"]:
        _end_marker(dated, "VERIFY_FAILED")
        return finish("VERIFY_FAILED", do_prune=False,
                      blocker=f"the copy {dated / COPY_DIR} did not verify: no record, left in place for a person")
    _end_marker(dated, "COPIED")
    return finish("COPIED", do_prune=True, record=read_record(dated))


def _resume_problem(dated: Path, record: dict[str, Any]) -> str | None:
    """Why the verification of an existing copy cannot be continued (``None``: it can)."""
    try:
        copy = Store(dated / COPY_DIR)
        return copy.copy_binding_problem() or (None if copy.copy_id == record.get("copy_id") else "the record names another copy")
    except (StoreError, OSError, ValueError) as error:
        return f"{type(error).__name__}: {error}"


EXIT_CODES = {"SUPPLEMENTED": 0, "UNCHANGED": 0, "CONFLICT": 1, "SOURCE_DAMAGED": 1,     # the lasting copy
              "COPIED": 0, "RESUMED": 0, "ALREADY_VERIFIED": 0, "VERIFY_FAILED": 1, "COPY_FAILED": 1, "STATES_MISSING": 1,
              "FILES_MISSING": 1, "BLOCKED_LOCK": 3,
              "BLOCKED_UNVERIFIED_PRESENT": 3, "BLOCKED_ACTIVE": 3}


def exit_code(out: dict[str, Any]) -> int:
    """The exit code of one run: the outcome's own, except that a good copy with a removal that did not complete, or a verified
    copy altered since, is 3."""
    code = EXIT_CODES.get(out.get("outcome"), 1)
    retention = out.get("retention") or {}
    unfinished = retention.get("removal_left") or [r for r in retention.get("removed") or [] if r.get("outcome") != "REMOVED"]
    return 3 if code == 0 and (unfinished or out.get("copy_altered")) else code

__all__ = ["run_backup", "exit_code", "prune", "classify", "read_record", "read_started", "clear_interrupted", "newest_verified", "status",
           "RECORD", "STARTED", "LOG", "COPY_DIR", "EXIT_CODES", "KEEP_DEFAULT", "STALE_HOURS_DEFAULT"]
