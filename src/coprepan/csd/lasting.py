"""The lasting copy of a CSD store: one per medium, each file stored once, a run adds only what is new (CPD-0089).

    <root>/lasting/store                    the copy, a complete store with every state the source ever had
    <root>/lasting/LASTING_COPY.json        says that it is one, and of which medium
    <root>/lasting/FILE_FIXITY.jsonl        what the bytes of each file were found to be on this medium, and when they were last read
    <root>/lasting/BACKUP_VERIFIED.json     the verification record on D: (``PRESERVE_VERIFIED.json`` on PRESERVATION)
    <root>/lasting/set_aside/               damaged files a repair replaced; for a person, never read again

The store is append-only and content-addressed: objects, catalogues and frozen states are written once, the registers only grow.
A copy that is supplemented therefore holds every state, each complete and readable by itself, without a chain of differences and
without a second format. A restore is ``copy-store`` from it, or a plain copy followed by ``verify``.

What a run does with a file of the source:

* **not held** -- copied through a temporary file, flushed, read back and compared, then moved into place. An object whose bytes do
  not have its name is not taken over (``damaged_source``).
* **held** -- not copied again. Another size, or other bytes found by the re-reading, means damage: the file is replaced only by a
  source file with exactly the bytes this copy had recorded for it, and the damaged one is set aside (``repaired``). Otherwise
  nothing is touched (``conflicts``).
* **a register that grew** (``*.jsonl``, ``TYPES.json``) -- replaced only by a version that contains all of the held one.
* **an object the source moved** to ``retired/`` or ``quarantine/`` -- moved in the copy too: a withdrawal takes effect there.
* **gone at the source** -- kept and named (``only_here``). A loss at the source never reaches the copy; nothing is deleted here.

States are completed after everything they bind and the registry after them, and only when nothing before was refused. So an
interrupted or refused run leaves the earlier states whole, and the next run carries on. The copy has its own copy state
(``COPY_ID``, evidence, seals); the source's is never taken over.

A copy that is written once and read for years needs regular reading: every run re-reads the files read longest ago for a bounded
time (``reread_seconds``), whatever state binds them. The verification of the states and the fixity rotation (``backup_verify``,
``protection``) work on this copy as they did on the dated ones."""

from __future__ import annotations

import contextlib
import datetime as _dt
import hashlib
import json
import os
import time
from pathlib import Path
from typing import Any, Callable, Mapping

from . import backup as B
from .identity import sha256_file
from .store import Store, StoreError, utc_now

NAME = B.LASTING
MARKER = "LASTING_COPY.json"
SCHEMA = "coprepan-csd-lasting-copy/v1"
STORE_DIR = B.COPY_DIR
SET_ASIDE = "set_aside"
REREAD_SECONDS_DEFAULT = 300.0
CONTENTS_KEPT = 60                              # how many earlier contents a record names (the age of an unpreserved one)
LEDGER_AGE_DAYS = 36500                         # the ledger's rows do not expire here: the re-reading takes the oldest first
LOCK_WAIT_SECONDS_DEFAULT = 3600.0              # a day's state (one a day, frozen in the evening) may still be written when the backup starts
BLOCK = 1 << 20
HELD_WAITS = (0.2, 0.5, 1.0, 2.0, 5.0, 10.0)   # seconds: somebody else holds a file for a moment


# --- what a store copy holds -----------------------------------------------------------------------------------------------------

ACCEPTED_LOSSES = "accepted_file_losses.json"         # in the backup root, written by a person: {path: reason}
TEMPORARY_DIR = ".tmp"                                   # the store's scratch directory (Store.tmp_dir)
ADDRESSED_DIRS = ("objects", "retired", "quarantine")    # files named by the SHA-256 of their bytes; a recorded decision moves them
Listing = dict[str, tuple[int, Path]]


def payload(store_dir: Path) -> Listing:
    """``relative path -> (size, path)`` of what a store copy holds, per-copy artifacts and temporary files left out. A link is
    listed with size -1, which no copy "holds"."""
    from . import copying

    out: Listing = {}
    pending = [Path(store_dir)]
    while pending:
        here = pending.pop()
        with os.scandir(here) as entries:
            for entry in entries:
                path = Path(entry.path)
                rel = path.relative_to(store_dir)
                if rel.parts[0] == TEMPORARY_DIR:
                    continue
                if entry.is_dir(follow_symlinks=False):
                    pending.append(path)
                elif not copying._is_copy_state(rel):
                    out[rel.as_posix()] = (-1 if entry.is_symlink() else entry.stat(follow_symlinks=False).st_size, path)
    return out


def _begins_with(longer: Path, shorter: Path) -> bool:
    with open(longer, "rb") as theirs, open(shorter, "rb") as mine:
        while chunk := mine.read(1 << 20):
            if theirs.read(len(chunk)) != chunk:
                return False
    return True


def _types_contained(older: Path, newer: Path) -> bool:
    """Every registration of the older type register is in the newer one (a column registered all-null may have got its type)."""
    try:
        a, b = json.loads(older.read_text(encoding="utf-8")), json.loads(newer.read_text(encoding="utf-8"))
        return all(column in b[table] and (tag is None or b[table][column] == tag)
                   for table, columns in a.items() for column, tag in columns.items())
    except (ValueError, KeyError, TypeError, AttributeError):
        return False


def _goes_in_normal_operation(rel: str, listing: Listing, retired: set[str]) -> bool:
    parts = rel.split("/")
    if parts[0] != "releases" or len(parts) < 2:
        return False
    if parts[1].startswith("."):                                 # the directory of an interrupted freeze, set aside
        return True
    # a retired state (journalled), or a directory that was no state yet: an unfinished freeze, later set aside
    return len(parts) > 2 and (parts[1] in retired or f"releases/{parts[1]}/CSD_RELEASE.json" not in listing)


def accepted_losses(root: Path) -> set[str]:
    """Store paths a person accepted as changed or gone (a documented repair, say): each with a written reason, so that the check
    cannot stay red for good. The lasting copy keeps the file. Unreadable: nothing accepted."""
    try:
        doc = json.loads((Path(root) / ACCEPTED_LOSSES).read_text(encoding="utf-8"))
        return {path for path, reason in doc.items() if isinstance(reason, str) and reason.strip()}
    except (OSError, ValueError, AttributeError):
        return set()


def _move(source: Path, target: Path) -> None:
    """``os.replace``, again after a moment while somebody else holds a file: a share or a virus scanner reads a file that was just
    written and refuses its renaming for that long (WinError 32 and 5). After the last wait the error stands."""
    for wait in HELD_WAITS:
        try:
            os.replace(source, target)
            return
        except PermissionError:
            time.sleep(wait)
    os.replace(source, target)


class SupplementRefused(StoreError):
    pass


def _order(rel: str) -> int:
    """Content first, the statement that it is there last."""
    if rel == "REGISTRY.jsonl":
        return 4
    if rel == "INTAKES.jsonl":
        return 3
    if rel.startswith("releases/"):
        return 2 if rel.endswith("/CSD_RELEASE.json") else 1
    return 0


def _write(source: Path, target: Path, *, expected: str | None) -> tuple[int, str | None]:
    """(bytes, SHA-256). Written beside its place, read back, then moved into it. ``None``: the source has not the ``expected`` bytes,
    nothing was taken over."""
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = target.with_name(target.name + ".tmp")
    read, size = hashlib.sha256(), 0
    with open(source, "rb") as src, open(temporary, "wb") as dst:
        while block := src.read(BLOCK):
            read.update(block)
            dst.write(block)
            size += len(block)
        dst.flush()
        os.fsync(dst.fileno())
    if expected is not None and read.hexdigest() != expected:
        os.remove(temporary)                                       # this run's own temporary file
        return size, None
    if sha256_file(temporary) != read.hexdigest():
        os.remove(temporary)
        raise OSError(f"{target}: read back with other content than written")
    _move(temporary, target)
    return size, read.hexdigest()


def _is_register(rel: str) -> bool:
    return rel.endswith(".jsonl") or rel == "TYPES.json"


def _contains(rel: str, theirs: Path, mine: Path, source: Path) -> bool:
    """Whether the source's register ``theirs`` holds everything of the copy's ``mine``."""
    if rel == "TYPES.json":
        return _types_contained(mine, theirs)
    if theirs.stat().st_size >= mine.stat().st_size and _begins_with(theirs, mine):
        return True
    return rel == "REGISTRY.jsonl" and any(_begins_with(p, mine) for p in sorted((source / "provenance" / "registry").glob("epoch-*.jsonl")))


def _open_root(root: Path, medium: str) -> None:
    marker = root / MARKER
    if marker.is_file():
        about = json.loads(marker.read_text(encoding="utf-8"))
        if about.get("schema") != SCHEMA or about.get("medium") != medium:
            raise SupplementRefused(f"{root}: the lasting copy of {about.get('medium')!r}, not of {medium!r}")
    elif root.exists() and any(root.iterdir()):
        raise SupplementRefused(f"{root}: holds something that is no lasting copy")
    else:
        root.mkdir(parents=True, exist_ok=True)
        marker.write_text(json.dumps({"schema": SCHEMA, "medium": medium, "created_utc": utc_now()}, indent=1) + "\n", encoding="utf-8")


@contextlib.contextmanager
def _held(*places: Path):
    """The writer locks of the stores involved; a lock whose owner provably no longer exists is taken over first."""
    from .preserve import _clear_dead_writer_lock

    with contextlib.ExitStack() as stack:
        for place in places:
            if (place / "STORE.json").is_file():
                _clear_dead_writer_lock(place)
                stack.enter_context(Store(place).writer("lasting copy"))
        yield


def supplement(source: Path | str, root: Path | str, *, medium: str, stop: Callable[[], str | None] | None = None,
               max_bytes_per_second: int | None = None, reread_seconds: float | None = REREAD_SECONDS_DEFAULT,
               reread_all: bool = False, lock_source: bool = True, sleep: Callable[[float], None] = time.sleep) -> dict[str, Any]:
    """Bring ``<root>/store`` up to ``source``. ``stop`` is asked before each file; what is left is done by the next run."""
    from .preserve import _FileLedger, _addressed

    src, root = Path(source), Path(root)
    dst = root / STORE_DIR
    a, b = Path(os.path.abspath(src)), Path(os.path.abspath(dst))  # lexical: a DFS share path is never resolved
    if a == b or a.is_relative_to(b) or b.is_relative_to(a):
        raise SupplementRefused(f"{dst}: source and copy are the same place or lie in each other")
    if not (src / "STORE.json").is_file():
        raise SupplementRefused(f"{src}: no scientific dataset store")
    _open_root(root, medium)
    started = time.perf_counter()
    out: dict[str, Any] = {"source": str(src), "copy": str(dst), "copied": 0, "bytes": 0, "grown": [], "moved": 0, "left": 0, "reread": 0,
                           "reread_bytes": 0, "repaired": [], "conflicts": [], "damaged_source": [], "only_here": [], "new_states": [],
                           "stopped": None}
    with _held(*((src, dst) if lock_source else (dst,))):
        ledger = _FileLedger(root / "FILE_FIXITY.jsonl", LEDGER_AGE_DAYS)
        theirs = {rel: v for rel, v in payload(src).items() if rel != ".writer.lock.released"}
        held = payload(dst) if dst.is_dir() else {}

        def note(rel: str, sha: str) -> None:
            st = os.stat(dst / rel)
            ledger.note(rel, st.st_size, st.st_mtime_ns, sha)

        def recorded(rel: str) -> str | None:
            return _addressed(Path(rel)) or (ledger.rows.get(rel) or {}).get("sha256")

        def paced(nbytes: int, begun: float) -> None:
            if max_bytes_per_second:
                sleep(max(0.0, nbytes / max_bytes_per_second - (time.perf_counter() - begun)))

        def repair(rel: str, why: str) -> bool:
            want = recorded(rel)
            if want is None or rel not in theirs or sha256_file(theirs[rel][1]) != want:
                out["conflicts"].append(f"{rel}: {why}; the source has not the bytes recorded for it")
                return False
            aside = root / SET_ASIDE / f"{utc_now().replace(':', '')}-{rel.replace('/', '_')}"
            aside.parent.mkdir(exist_ok=True)
            _move(dst / rel, aside)
            _size, sha = _write(theirs[rel][1], dst / rel, expected=want)
            if sha is None:                                         # the source changed between two readings
                _move(aside, dst / rel)
                out["conflicts"].append(f"{rel}: {why}; the source changed while it was read")
                return False
            note(rel, sha)
            out["repaired"].append(f"{rel}: {why}")
            return True

        try:
            # 1. what is held: its size, then the bytes of the files read longest ago
            whole = []
            for rel, (size, path) in sorted(held.items()):
                if rel in theirs and not _is_register(rel) and theirs[rel][0] != size:
                    repair(rel, f"{size} bytes, the source has {theirs[rel][0]}")
                else:
                    whole.append(rel)
            whole.sort(key=lambda rel: str((ledger.rows.get(rel) or {}).get("verified_utc") or ""))
            until = time.perf_counter() + (reread_seconds or 0)
            for rel in whole:
                unread = rel not in ledger.rows                     # a run cut off before it could note the file
                if not (unread or reread_all or time.perf_counter() < until):
                    break
                if stop is not None and (why := stop()):
                    out["stopped"] = why
                    break
                begun = time.perf_counter()
                sha, want = sha256_file(held[rel][1]), recorded(rel)
                out["reread"] += 1
                out["reread_bytes"] += held[rel][0]
                if _is_register(rel) and sha != want and rel in theirs and _contains(rel, theirs[rel][1], held[rel][1], src):
                    want = sha                                      # it had grown when the run was cut off
                if want is None and rel in theirs:
                    want = sha256_file(theirs[rel][1])
                    if sha != want:
                        out["conflicts"].append(f"{rel}: differs from the source, and no earlier reading says which one is right")
                        continue
                if want is not None and sha != want:
                    repair(rel, "its bytes changed on this medium")
                else:
                    note(rel, sha)
                paced(held[rel][0], begun)
            for rel in sorted(set(ledger.rows) - set(held) - set(theirs)):
                if not any("/".join((d, *rel.split("/")[1:])) in held for d in ADDRESSED_DIRS if rel.split("/")[0] in ADDRESSED_DIRS):
                    out["conflicts"].append(f"{rel}: gone from this copy and from the source")
            # 2. what is new
            todo = sorted(theirs, key=lambda rel: (_order(rel), rel))
            for n, rel in enumerate(todo):
                size, path = theirs[rel]
                target, mine, parts = dst / rel, held.get(rel), rel.split("/")
                if size < 0:
                    out["conflicts"].append(f"{rel}: a link, not a file")
                    continue
                if mine is not None and (not _is_register(rel) or (mine[0] == size and _begins_with(path, mine[1]))):
                    continue
                if _order(rel) and (out["conflicts"] or out["damaged_source"]):
                    out["left"] = len(todo) - n                     # no state is completed on a copy with an open finding
                    break
                why = out["stopped"] or (stop() if stop is not None else None)
                if why:
                    out.update(stopped=why, left=len(todo) - n)
                    break
                if mine is not None:
                    if not _contains(rel, path, mine[1], src):
                        out["conflicts"].append(f"{rel}: the source does not contain what the copy holds")
                        continue
                    out["grown"].append(rel)
                elif parts[0] in ADDRESSED_DIRS:
                    old = next((o for d in ADDRESSED_DIRS if (o := "/".join((d, *parts[1:]))) in held and o not in theirs), None)
                    if old is not None:
                        if held[old][0] != size:
                            out["conflicts"].append(f"{old}: {held[old][0]} bytes in the copy, {size} at the source's {rel}")
                            continue
                        target.parent.mkdir(parents=True, exist_ok=True)
                        _move(held.pop(old)[1], target)
                        ledger.rows.pop(old, None)
                        note(rel, recorded(rel) or sha256_file(target))
                        out["moved"] += 1
                        continue
                begun = time.perf_counter()
                nbytes, sha = _write(path, target, expected=None if _is_register(rel) else recorded(rel))
                if sha is None:
                    out["damaged_source"].append(rel)
                    continue
                if mine is None and rel in ledger.rows:
                    out["repaired"].append(f"{rel}: was missing here")
                note(rel, sha)
                out["copied"] += 1
                out["bytes"] += nbytes
                if len(parts) == 3 and parts[0] == "releases" and parts[2] == "CSD_RELEASE.json":
                    out["new_states"].append(parts[1])
                paced(nbytes, begun)
        finally:
            ledger.flush()
        if ledger.read:
            _compact(ledger)
        out["only_here"] = sorted(r for r in held if r not in theirs)
        now_held = payload(dst)
        out["files_held"], out["bytes_held"] = len(now_held), sum(size for size, _p in now_held.values())
        out["content_key"] = content_key(now_held)
    out["complete"] = not (out["conflicts"] or out["damaged_source"] or out["left"])
    out["seconds"] = round(time.perf_counter() - started, 2)
    return out


def _compact(ledger) -> None:
    """One row per file: the ledger is appended to within a run and rewritten in one step after it."""
    temporary = ledger.path.with_name(ledger.path.name + ".tmp")
    with open(temporary, "w", encoding="utf-8", newline="\n") as handle:
        handle.write("".join(json.dumps(ledger.rows[rel], sort_keys=True) + "\n" for rel in sorted(ledger.rows)))
        handle.flush()
        os.fsync(handle.fileno())
    _move(temporary, ledger.path)


def content_key(listing: Mapping[str, tuple[int, Path]]) -> str:
    """Names and sizes of everything held: objects are named by their bytes, states are written once and registers only grow, so two
    lasting copies with the same key hold the same content."""
    lines = "".join(f"{rel}\t{listing[rel][0]}\n" for rel in sorted(listing) if rel != ".writer.lock.released")
    return hashlib.sha256(lines.encode("utf-8")).hexdigest()


def _write_json(path: Path, value: Any) -> None:
    temporary = path.with_name(path.name + ".tmp")
    with open(temporary, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps(value, indent=1, sort_keys=True) + "\n")
        handle.flush()
        os.fsync(handle.fileno())
    _move(temporary, path)


def _losses(root: Path, source: Path, copy: Path, only_here: list[str]) -> list[str]:
    """What the copy holds and the source no longer does, without what goes in normal operation (a retired state, an unfinished
    freeze) and what a person accepted (``accepted_file_losses.json``)."""
    from . import retention

    retired: set[str] = set()
    for event in retention.journal(source):
        if event["event"] == "STATE_RETIRED":
            retired.add(event["state"])
        elif event["event"] == "STATE_RESTORED":
            retired.discard(event["state"])
    accepted, listing = accepted_losses(root), payload(copy)
    return [rel for rel in only_here if rel not in accepted and not _goes_in_normal_operation(rel, listing, retired)]


# --- the local copy (BACKUP, D:) ------------------------------------------------------------------------------------------------


def run_backup(store: Path | str, root: Path | str, *, verify_budget_seconds: float | None = B.VERIFY_BUDGET_SECONDS_DEFAULT,
               reverify_days: float | None = None, reread_seconds: float | None = REREAD_SECONDS_DEFAULT, reread_all: bool = False,
               now: _dt.datetime | None = None, lock_wait_seconds: float = LOCK_WAIT_SECONDS_DEFAULT,
               sleep: Callable[[float], None] = time.sleep) -> dict[str, Any]:
    """One run of the local lasting copy. A store another writer holds is waited for (``lock_wait_seconds``). ``outcome``: ``SUPPLEMENTED``, ``UNCHANGED`` (nothing new; the copy was confirmed),
    ``FILES_MISSING`` (supplemented and verified, but the source lost files the copy holds), ``CONFLICT`` / ``SOURCE_DAMAGED`` (named; no
    state completed, the record of the run before stands and ages), ``VERIFY_FAILED`` (the record is withdrawn; the next run reads the
    whole copy and repairs what the source can prove), ``COPY_FAILED`` (the next run carries on), ``BLOCKED_LOCK``."""
    from . import backup_verify

    root = Path(root)
    B.usable_root(root)
    root.mkdir(exist_ok=True)
    place = root / NAME
    reverify_days = backup_verify.REVERIFY_DAYS_DEFAULT if reverify_days is None else float(reverify_days)
    result: dict[str, Any] = {"event": "backup", "kind": "lasting", "at": utc_now(), "date": NAME, "store": str(store), "root": str(root)}

    def finish(outcome: str, **extra: Any) -> dict[str, Any]:
        result.update(outcome=outcome, **extra)
        B._append_log(root, {k: v for k, v in result.items() if k != "record"})
        return result

    previous = B.read_record(place)
    withdrawn = previous is None and (place / B.RETRACTED).is_file()
    damaged = _reported_damage(root, "BACKUP", (previous or {}).get("copy_id"))
    B._append_log(root, {"event": "backup_started", "kind": "lasting", "at": utc_now()})
    waited, added = 0.0, None
    while added is None:
        try:
            added = supplement(store, place, medium="BACKUP", reread_seconds=reread_seconds, reread_all=reread_all or withdrawn or damaged)
        except SupplementRefused:
            raise
        except StoreError as error:
            if "another writer holds the store" not in str(error):
                return finish("COPY_FAILED", blocker=str(error)[:300])
            if waited >= lock_wait_seconds:
                return finish("BLOCKED_LOCK", blocker=f"{str(error)[:300]} (waited {waited:.0f} s)")
            sleep(30.0)
            waited += 30.0
        except OSError as error:
            return finish("COPY_FAILED", blocker=f"{type(error).__name__}: {str(error)[:300]}; the next run carries on")
    result["supplement"] = _short(added)
    if not added["complete"]:
        found = [*added["conflicts"], *(f"{rel}: its bytes do not have its name at the source" for rel in added["damaged_source"])]
        return finish("CONFLICT" if added["conflicts"] else "SOURCE_DAMAGED", blocker=f"{len(found)} finding(s), e.g. {found[0]}")
    if damaged:
        _damage_resolved(root, "BACKUP")
    contents = list((previous or {}).get("contents") or [])
    if not contents or contents[-1]["key"] != added["content_key"]:
        contents = [*contents, {"key": added["content_key"], "at": utc_now()}][-CONTENTS_KEPT:]
    head = {"created_by": B.CREATED_BY, "kind": "lasting", "date": NAME, "at": utc_now(), "ok": True, "source": str(store),
            "copy": STORE_DIR, "files_copied": added["files_held"], "bytes_copied": added["bytes_held"], "files_added": added["copied"],
            "bytes_added": added["bytes"], "content_key": added["content_key"], "contents": contents}

    def retract() -> None:
        if (place / B.RECORD).is_file():
            _move(place / B.RECORD, place / B.RETRACTED)

    try:
        checked = backup_verify.verify_copy(root, place, budget_seconds=verify_budget_seconds, reverify_days=reverify_days, now=now,
                                            publish=lambda fields: _write_json(place / B.RECORD, {**head, **fields}), retract=retract,
                                            previous=previous)
    except (StoreError, OSError) as error:                          # what was published claims only what was verified
        return finish("COPY_FAILED", blocker=f"the verification was cut off: {type(error).__name__}: {str(error)[:300]}")
    result["verification"] = {k: checked.get(k) for k in ("ok", "failed", "carried", "complete", "verification_seconds", "verification")}
    if not checked["ok"]:
        retract()
        return finish("VERIFY_FAILED", blocker=f"{checked['failed'][:5] or 'a required state'} did not verify on the lasting copy")
    result["record"] = B.read_record(place)
    lost = _losses(root, Path(store), place / STORE_DIR, added["only_here"])
    if lost:
        return finish("FILES_MISSING", files_missing=lost[:50], files_missing_count=len(lost),
                      blocker=f"{len(lost)} file(s) the copy holds are gone at the source, e.g. {lost[0]}")
    return finish("SUPPLEMENTED" if added["copied"] or added["moved"] else "UNCHANGED")


def _short(added: Mapping[str, Any]) -> dict[str, Any]:
    out = {k: added[k] for k in ("copied", "bytes", "moved", "left", "reread", "reread_bytes", "stopped", "files_held", "bytes_held", "seconds")}
    for name in ("grown", "new_states", "repaired", "conflicts", "damaged_source", "only_here"):
        out[name] = added[name][:20]
        out[f"{name}_count"] = len(added[name])
    return out


def _reported_damage(root: Path, role: str, copy_id: str | None) -> bool:
    from . import protection

    entry = (protection.read_status(root).get("copies") or {}).get(role) or {}
    return bool(copy_id) and entry.get("copy_id") == copy_id and (entry.get("result") == "FAIL" or bool(entry.get("damaged")))


def _damage_resolved(root: Path, role: str) -> None:
    """Every file of the copy was read again and is right: the finding of the rotation is history."""
    from . import protection

    doc = protection.read_status(root)
    entry = doc["copies"][role]
    entry["damage_resolved"] = {"at": utc_now(), "was": entry.pop("damaged", None)}
    entry["result"] = "PASS"
    protection._write_json_atomic(root / protection.STATUS, doc)


# --- the copy on PRESERVATION -----------------------------------------------------------------------------------------------------


def run_preserve(backup_root: Path | str, to_root: Path | str, *, hold: Callable[[], tuple[str, str] | None] | None = None,
                 max_bytes_per_second: int | None = None, max_minutes: float | None = None, require_other_volume: bool = True,
                 on_share_failure: Callable[[str], None] | None = None, on_share_success: Callable[[], None] | None = None,
                 stale_hours: float = B.STALE_HOURS_DEFAULT, verify_max_minutes: float | None = None,
                 reread_seconds: float | None = REREAD_SECONDS_DEFAULT, fixity_budget_seconds: float | None = None,
                 sleep: Callable[[float], None] = time.sleep) -> dict[str, Any]:
    """The verified local lasting copy supplements the one on PRESERVATION. The rules of the share are those of ``preserve``: the hold is
    asked before the share is touched and between files, the transfer is paced and bounded, one run at a time; what was transferred
    before a stop stays and is not sent again. ``outcome`` (exit codes: ``preserve.EXIT_CODES``): ``PRESERVED``, ``ALREADY_PRESERVED``,
    ``NO_VERIFIED_BACKUP``, ``SOURCE_NOT_INTACT``, ``SCHEDULED_PAUSE`` / ``DEFERRED_*`` (the hold), ``STOPPED_HELD`` /
    ``STOPPED_TIME_BUDGET`` (resumable), ``SHARE_UNAVAILABLE``, ``BLOCKED_ACTIVE``, ``BLOCKED_LOCK``, ``REFUSED``, ``VERIFY_FAILED``,
    ``COPY_FAILED``."""
    from . import preserve as P

    backup_root, to_root = Path(backup_root), Path(to_root)
    result: dict[str, Any] = {"event": "preserve", "kind": "lasting", "at": utc_now(), "backup_root": str(backup_root), "to_root": str(to_root)}
    reached = False
    record = B.read_record(backup_root / NAME)
    budget = P.protection.BUDGET_SECONDS_DEFAULT if fixity_budget_seconds is None else fixity_budget_seconds

    def finish(outcome: str, **extra: Any) -> dict[str, Any]:
        result.update(outcome=outcome, **extra)
        newest = result["newest_verified_backup"] = P.backups_newest(backup_root, stale_hours=stale_hours)
        if newest["stale"]:
            result["attention"] = [newest["attention"]]
        if budget:
            rotation = result["protection_rotation"] = P._rotate_copies(backup_root, to_root, outcome, result, reached, budget)
            if rotation.get("attention"):
                result["attention"] = [*result.get("attention", []), *rotation["attention"]]
        P._note_state(backup_root, result, (NAME, record) if record else None)
        for place in (backup_root, *((to_root,) if reached else ())):
            with contextlib.suppress(OSError):
                P._append_log(place, result)
        return result

    if record is None:
        return finish("NO_VERIFIED_BACKUP", blocker=f"{backup_root / NAME} is no verified lasting copy: nothing to preserve")
    result.update(date=NAME, source_backup_copy_id=record.get("copy_id"), source_backup_verified_at=record.get("at"))
    source = backup_root / NAME / STORE_DIR
    problem = B._resume_problem(backup_root / NAME, record)
    if problem or _reported_damage(backup_root, "BACKUP", record.get("copy_id")):
        return finish("SOURCE_NOT_INTACT", blocker=f"the local lasting copy is not intact ({problem or 'its fixity rotation failed'})")
    last = P.read_state(backup_root).get("last_preserved") or {}
    held = hold() if hold is not None else None
    if held:
        if last.get("date") == NAME and last.get("content_key") == record["content_key"]:
            return finish("ALREADY_PRESERVED", basis="local record (preserve_state.json); the share was not contacted", preserved=last,
                          note=f"{held[0]}: {held[1]}")
        return finish(held[0], reason=held[1], blocker=f"{held[0]}: {held[1]}; the share is not touched, the copy stays a pending job")
    lock = None
    place = to_root / NAME
    try:
        if not to_root.parent.is_dir():
            raise OSError(f"{to_root.parent}: the PRESERVATION root's parent is unreachable")
        to_root.mkdir(exist_ok=True)
        if require_other_volume and os.stat(to_root).st_dev == os.stat(backup_root).st_dev:
            return finish("REFUSED", blocker=f"{to_root} is on the volume of the BACKUP copy: that is no second copy")
        reached = True
        lock = P._acquire_lock(to_root)
        if on_share_success:
            on_share_success()
        there = P.read_record(place) or {}
        damaged = _reported_damage(backup_root, "PRESERVATION", there.get("copy_id")) or (place / P.FAILED_RECORD).is_file()
        halt = P._VerifyStop(hold, max_minutes)
        added = supplement(source, place, medium="PRESERVATION", stop=halt, max_bytes_per_second=max_bytes_per_second,
                           reread_seconds=reread_seconds, reread_all=damaged, sleep=sleep)
        result["supplement"] = _short(added)
        if added["stopped"]:
            return finish(halt.outcome or "STOPPED_HELD", reason=added["stopped"], resumable=True,
                          blocker=f"{added['stopped']}; what was transferred stays, the next run carries on")
        if not added["complete"]:
            found = [*added["conflicts"], *added["damaged_source"]]
            return finish("COPY_FAILED", blocker=f"{len(found)} finding(s) on the lasting copies, e.g. {found[0]}")
        ledger = P._FileLedger(place / "FILE_FIXITY.jsonl", LEDGER_AGE_DAYS)
        halt = P._VerifyStop(hold, None)
        checked = P._verify_copy(source, place / STORE_DIR, stop=halt, seal_max_age_days=P.SOURCE_SEAL_MAX_AGE_DAYS,
                                 ledger=ledger, other_budget=(lambda: P._VerifyStop(hold, verify_max_minutes)) if verify_max_minutes else None)
        result["verification"] = {k: checked.get(k) for k in ("outcome", "ok", "stopped", "problems", "objects", "seconds")}
        if checked["outcome"] == "INCOMPLETE":
            return finish(halt.outcome or "STOPPED_TIME_BUDGET", reason=checked.get("stopped"), resumable=True,
                          blocker=f"{checked.get('stopped')}; the verification so far is kept, the next run carries on")
        if not checked["ok"] or checked["copy_id"] == record.get("copy_id"):
            if (place / P.RECORD).is_file():
                _move(place / P.RECORD, place / P.FAILED_RECORD)
            else:
                _write_json(place / P.FAILED_RECORD, {"at": utc_now(), "problems": checked.get("problems")})
            return finish("VERIFY_FAILED", blocker=f"the lasting copy on PRESERVATION did not verify: {(checked.get('problems') or [])[:3]}; "
                                                   "the next run reads all of it and repairs what the local copy can prove")
        if damaged:
            with contextlib.suppress(OSError):
                _move(place / P.FAILED_RECORD, place / (P.FAILED_RECORD + ".resolved"))
            if _reported_damage(backup_root, "PRESERVATION", there.get("copy_id")):
                _damage_resolved(backup_root, "PRESERVATION")
        levels = checked["levels"]
        proof = {"created_by": P.CREATED_BY, "kind": "lasting", "date": NAME, "at": utc_now(), "ok": True, "source": str(source),
                 "source_backup_copy_id": record.get("copy_id"), "source_backup_verified_at": record.get("at"), "copy": STORE_DIR,
                 "copy_id": checked["copy_id"], "policy": "coprepan-csd-preservation/3", **levels, "content_key": added["content_key"],
                 "verification_complete": not levels["other_states"]["not_verified"], "protection_key": P.protection_key(source),
                 "files_copied": added["files_held"], "bytes_copied": added["bytes_held"], "files_added": added["copied"],
                 "bytes_added": added["bytes"], "verified": checked["states"], "host": lock["host"], "pid": lock["pid"]}
        _write_json(place / P.RECORD, proof)
        return finish("PRESERVED" if added["copied"] or added["moved"] or not there else "ALREADY_PRESERVED", preserved=P._preserved(proof))
    except P.Busy as error:
        return finish("BLOCKED_ACTIVE", blocker=str(error)[:400])
    except SupplementRefused as error:
        return finish("REFUSED", blocker=str(error)[:300])
    except StoreError as error:
        return finish("BLOCKED_LOCK" if "another writer holds the store" in str(error) else "COPY_FAILED", blocker=str(error)[:300])
    except OSError as error:
        if on_share_failure:
            on_share_failure(f"csd preserve: {type(error).__name__}: {error}")
        return finish("SHARE_UNAVAILABLE", blocker=f"{type(error).__name__}: {str(error)[:300]}; what was transferred stays, the next run carries on")
    finally:
        if lock is not None:
            P._release_lock(to_root, lock)


def pending_since(record: Mapping[str, Any], last: Mapping[str, Any]) -> str | None:
    """Since when the local lasting copy holds something PRESERVATION does not (``None``: it holds everything)."""
    if last.get("date") == NAME and last.get("content_key") == record.get("content_key"):
        return None
    contents = record.get("contents") or []
    done = next((n for n, c in enumerate(contents) if last.get("date") == NAME and c["key"] == last.get("content_key")), -1)
    return contents[done + 1]["at"] if done + 1 < len(contents) else record.get("at")


__all__ = ["NAME", "MARKER", "SCHEMA", "SupplementRefused", "supplement", "run_backup", "run_preserve", "content_key", "pending_since"]
