"""Recovery of an orphaned writer lock of a CSD store (``Store.writer``) -- only when it is provably orphaned.

A writer lock (``.writer.lock``) names its holder, host, process id and the process's start time. A lock is taken over only if
every one of these holds; otherwise the store stays locked and the answer names the blocker an operator has to resolve:

1. the lock is readable and names its owner unambiguously: host, pid and the process start time (a lock written before the
   start time was recorded is never taken over: its pid cannot be told from a reused one);
2. the owner ran on THIS host (a process elsewhere cannot be checked from here);
3. the owner process provably no longer exists: no process has that pid, or the process that has it started at another time
   (the pid was reused) or has exited. A process that cannot be inspected (access denied) counts as alive;
4. no other recovery runs (``.writer.lock.recovery``, taken exclusively) and the lock is still the one judged, re-read inside
   that section -- so a recovery never removes a lock a live writer has taken in the meantime;
5. the work index's journal (when an index is given) is readable and shows at most one begun intake: the next intake then
   resumes it as ``press_incremental`` does (adopts a state frozen but not committed after recomputing it, or abandons one never
   frozen). SQLite rolls back the dead writer's uncommitted transaction itself.

The age of a lock is never a reason. The takeover is one atomic rename: the lock becomes ``.writer.lock.stale-<time>-<pid>``
(kept as evidence, never deleted), and a line is appended to ``.writer.lock.recovery.jsonl`` (who, when, why, the journal).
"""

from __future__ import annotations

import json
import os
import socket
import sqlite3
import sys
from pathlib import Path
from typing import Any, Callable

from .store import utc_now

LOCK = ".writer.lock"
SECTION = ".writer.lock.recovery"
LOG = ".writer.lock.recovery.jsonl"
ABSENT, RUNNING, EXITED, UNKNOWN = "absent", "running", "exited", "unknown"


def this_host() -> str:
    return socket.gethostname()


def process_state(pid: int) -> tuple[str, int | None]:
    """(``absent`` | ``running`` | ``exited`` | ``unknown``, the process's start time as an integer or ``None``)."""
    if sys.platform == "win32":
        return _process_state_windows(pid)
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return ABSENT, None
    except PermissionError:
        return UNKNOWN, None
    try:
        fields = Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()
        return (EXITED if fields[0] in ("Z", "X") else RUNNING), int(fields[19])
    except (OSError, IndexError, ValueError):
        return UNKNOWN, None


def _process_state_windows(pid: int) -> tuple[str, int | None]:
    import ctypes
    from ctypes import wintypes

    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    k32.OpenProcess.restype = wintypes.HANDLE
    k32.OpenProcess.argtypes = (wintypes.DWORD, wintypes.BOOL, wintypes.DWORD)
    handle = k32.OpenProcess(0x1000, False, pid)              # PROCESS_QUERY_LIMITED_INFORMATION
    if not handle:
        err = ctypes.get_last_error()
        return (ABSENT, None) if err == 87 else (UNKNOWN, None)   # 87: no such process; 5: access denied
    try:
        created, exited, kernel, user = (wintypes.FILETIME() for _ in range(4))
        if not k32.GetProcessTimes(handle, ctypes.byref(created), ctypes.byref(exited), ctypes.byref(kernel), ctypes.byref(user)):
            return UNKNOWN, None
        code = wintypes.DWORD()
        if not k32.GetExitCodeProcess(handle, ctypes.byref(code)):
            return UNKNOWN, None
        start = (created.dwHighDateTime << 32) | created.dwLowDateTime
        return (RUNNING if code.value == 259 else EXITED), start         # 259: STILL_ACTIVE
    finally:
        k32.CloseHandle(handle)


def own_lock_fields() -> dict[str, Any]:
    """What ``Store.writer`` records about its process."""
    return {"pid": os.getpid(), "host": this_host(), "process_started": process_state(os.getpid())[1]}


def judge(record: Any, *, host: str, probe: Callable[[int], tuple[str, int | None]] = process_state) -> tuple[bool, str]:
    """(orphaned?, why). Pure apart from ``probe``: conditions 1-3 of the module text."""
    if not isinstance(record, dict) or not isinstance(record.get("pid"), int):
        return False, "the lock does not name its owner process"
    if not record.get("host") or record.get("process_started") is None:
        return False, "the lock does not record its owner's host and process start time (pid reuse cannot be excluded)"
    if record["host"] != host:
        return False, f"the owner ran on another host ({record['host']}); it cannot be checked from here"
    state, started = probe(record["pid"])
    if state == ABSENT:
        return True, f"no process has pid {record['pid']}"
    if state == UNKNOWN or started is None:
        return False, f"process {record['pid']} exists and cannot be inspected: it counts as alive"
    if started != record["process_started"]:
        return True, f"pid {record['pid']} belongs to another process now (started {started}, the owner {record['process_started']})"
    if state == EXITED:
        return True, f"process {record['pid']} has exited"
    return False, f"the owner process {record['pid']} is running: the store is in use"


def journal_state(index_path: Path | None) -> tuple[bool, dict[str, Any]]:
    """Condition 5: (resumable?, what the journal says). Read only."""
    if index_path is None:
        return True, {"index": None}
    if not Path(index_path).exists():
        return True, {"index": "absent"}
    try:
        db = sqlite3.connect(f"file:{Path(index_path).as_posix()}?mode=ro", uri=True)
        try:
            begun = db.execute("SELECT intake_no, state_id, cursor_from FROM journal WHERE status='BEGUN' ORDER BY intake_no").fetchall()
        finally:
            db.close()
    except sqlite3.Error as error:
        return False, {"index": "unreadable", "error": str(error)[:200]}
    info = {"begun": [{"intake_no": n, "state_id": s, "cursor_from": c} for n, s, c in begun]}
    if len(begun) > 1:
        return False, {**info, "why": "more than one begun intake: a person decides"}
    return True, info


def recover(store_root: Path | str, *, index_path: Path | str | None = None, actor: str = "csd lock recovery",
            probe: Callable[[int], tuple[str, int | None]] = process_state, host: str | None = None) -> dict[str, Any]:
    """Take over an orphaned writer lock, or say why not. ``status``: ``FREE`` (no lock), ``RECOVERED`` or ``BLOCKED``."""
    root = Path(store_root)
    lock = root / LOCK
    host = host or this_host()
    if not lock.exists():
        return {"status": "FREE"}
    section = root / SECTION
    try:
        with open(section, "x", encoding="utf-8") as handle:
            handle.write(json.dumps({"actor": actor, "since": utc_now(), **own_lock_fields()}))
    except FileExistsError:
        return {"status": "BLOCKED", "why": f"another recovery is in progress or was interrupted ({section.name} exists): a person decides"}
    try:
        try:
            raw = lock.read_text(encoding="utf-8")
        except FileNotFoundError:
            return {"status": "FREE"}
        try:
            record = json.loads(raw)
        except ValueError:
            record = None
        orphaned, why = judge(record, host=host, probe=probe)
        if not orphaned:
            return {"status": "BLOCKED", "why": why, "lock": raw[:300]}
        resumable, journal = journal_state(Path(index_path) if index_path is not None else None)
        if not resumable:
            return {"status": "BLOCKED", "why": "the work index's journal does not allow a resumption", "journal": journal, "lock": raw[:300]}
        if lock.read_text(encoding="utf-8") != raw:                     # still the lock judged (never a live writer's)
            return {"status": "BLOCKED", "why": "the lock changed while it was judged"}
        stamp = utc_now().replace(":", "").replace("-", "").replace(".", "")
        evidence = root / f"{LOCK}.stale-{stamp}-{record['pid']}"
        os.replace(lock, evidence)                                       # the takeover: one atomic rename
        entry = {"event": "STALE_WRITER_LOCK_RECOVERED", "at": utc_now(), "actor": actor, "by": own_lock_fields(), "why": why,
                 "lock": record, "evidence": evidence.name, "journal": journal}
        with open(root / LOG, "a", encoding="utf-8") as handle:
            handle.write(json.dumps(entry, sort_keys=True) + "\n")
            handle.flush()
            os.fsync(handle.fileno())
        return {"status": "RECOVERED", **{k: entry[k] for k in ("why", "evidence", "journal")}}
    finally:
        os.replace(section, root / f"{SECTION}.done")


__all__ = ["recover", "judge", "journal_state", "process_state", "own_lock_fields", "this_host", "LOCK"]
