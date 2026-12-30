"""The second and third copy of the runtime state that exists only on the workstation (decision CPD-0078).

**What is taken:** every file of the runtime workspace except what is protected elsewhere or provably rebuilt
(:data:`EXCLUDED`). A new directory is therefore protected without a change here.

**Format** (a target is a plain directory, written once, nothing is rewritten or deleted):

* ``segments/<name>.zst`` -- independent zstd frames, one per chunk (a file up to :data:`CHUNK` bytes is one chunk), with
  ``segments/<name>.idx`` (one line per chunk: SHA-256 of the content, offset, length). A segment counts once its index
  is there, so an interrupted run keeps what it finished;
* ``manifests/<run>.json.zst`` -- what a run saw: every file with size, modification time and chunks. Most manifests hold
  only what changed since the one before; every :data:`FULL_EVERY`-th is whole. A run is complete once its manifest is there.

Unchanged files (size and modification time) are not read again, an append-only table costs its new tail, and a file read
while it is written is cut at its last complete line (``.jsonl``) or taken at the next run. ``mirror`` copies the files a
second target lacks and reads each back; ``verify`` re-reads segments by age; ``restore`` writes files and checks every
chunk. No step deletes anything.
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import sqlite3
import tempfile
import time
from collections.abc import Callable, Iterable
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import zstandard

from .exclusive import exclusive

SCHEMA = "coprepan-state-backup/v1"
CHUNK = 16 * 1024 * 1024
SEGMENT = 256 * 1024 * 1024            # compressed bytes after which a segment is closed
FULL_EVERY = 30
VERIFY_DAYS = 90                       # as the fixity cycle of the preservation backup (CPD-0072)

# relative POSIX path (prefix of a directory, or a file name) -> why it is not taken
EXCLUDED = {
    "packs/": "preserved on PRESERVATION and BACKUP as sealed masters",
    "csd/store/": "the CSD store has its own BACKUP and PRESERVATION copies",
    "cache/": "re-seeded from the preserved manifests (primary_backup.seed_manifest_cache)",
    "checks/verified-": "cache of the controller's audit: a missing state runs the full audit",
}
WEEKLY = {"csd/index.sqlite": 7}       # rebuilt in principle, not proven; taken as a consistent snapshot, at most weekly
TRANSIENT = (".tmp", ".part", ".partial", ".lock", "-journal", "-wal", "-shm")
# areas whose files are removed or moved away in normal operation; a file gone anywhere else, or a shorter append-only table,
# is a LOSS. The preservation worker moves its queue entries on (to applied/ or rejected/, where they are expected to stay)
REMOVABLE = ("observatory/", "work/preservation_worker/inbox/", "work/preservation_worker/receipts/",
             "work/preservation_worker/supervisor/gave_up.json", "checks/integrity/progress.state", "checks/integrity/attempt.json")
REMOVABLE_NAMES = ("STOP",)            # a stop request is a file, removed when the work starts again


class StateBackupError(RuntimeError):
    pass


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _stamp() -> str:
    return _now().strftime("%Y%m%dT%H%M%S%fZ")


def _write(path: Path, data: bytes) -> None:
    """Whole or not at all, and read back."""
    part = path.with_name(path.name + ".part")
    with open(part, "wb") as handle:
        handle.write(data)
        handle.flush()
        os.fsync(handle.fileno())
    if part.read_bytes() != data:
        raise StateBackupError(f"{path.name}: what was read back is not what was written")
    os.replace(part, path)


def excluded(relative: str) -> bool:
    return relative.endswith(TRANSIENT) or any(relative == key or relative.startswith(key) for key in EXCLUDED)


def walk(source: Path) -> Iterable[tuple[str, int, int]]:
    stack = [""]
    while stack:
        prefix = stack.pop()
        with os.scandir(source / prefix) as entries:
            for entry in entries:
                relative = prefix + entry.name
                if entry.is_dir(follow_symlinks=False):
                    if not excluded(relative + "/"):
                        stack.append(relative + "/")
                elif not excluded(relative):
                    try:
                        status = entry.stat(follow_symlinks=False)
                    except FileNotFoundError:
                        continue
                    yield relative, status.st_size, status.st_mtime_ns


def chunk_index(target: Path) -> dict[str, tuple[str, int, int]]:
    index: dict[str, tuple[str, int, int]] = {}
    for path in sorted((target / "segments").glob("*.idx")):
        segment = path.name[:-4]
        for line in path.read_text(encoding="utf-8").splitlines():
            digest, offset, length = line.split()
            index[digest] = (segment, int(offset), int(length))
    return index


def manifests(target: Path) -> list[Path]:
    return sorted((target / "manifests").glob("*.json.zst"))


def _load(path: Path) -> dict[str, Any]:
    document = json.loads(zstandard.ZstdDecompressor().decompress(path.read_bytes()))
    if document.get("schema") != SCHEMA:
        raise StateBackupError(f"{path.name}: not a manifest of {SCHEMA}")
    return document


def listing(target: Path, name: str | None = None) -> tuple[dict[str, list[Any]], dict[str, Any] | None, int]:
    """The files of a run (the newest unless named): ``path -> [size, mtime_ns, [chunks]]``, its manifest and the number of
    manifests back to the whole one."""
    paths = manifests(target)
    if name is not None:
        paths = [p for p in paths if p.name <= f"{name}.json.zst"]
        if not paths or paths[-1].name != f"{name}.json.zst":
            raise StateBackupError(f"there is no manifest {name}")
    if not paths:
        return {}, None, 0
    chain = []
    wanted: str | None = paths[-1].name
    while wanted is not None:
        document = _load(target / "manifests" / wanted)
        chain.append(document)
        wanted = None if document["base"] is None else document["base"] + ".json.zst"
    files: dict[str, list[Any]] = {}
    for document in reversed(chain):
        files.update(document["changed"])
        for gone in document["removed"]:
            files.pop(gone, None)
    return files, chain[0], len(chain)


class _Segments:
    """Collects chunks into segment files; a segment counts once its index is written."""

    def __init__(self, target: Path, run: str) -> None:
        self.directory, self.run, self.number = target / "segments", run, 0
        self.buffer, self.rows, self.size = [], [], 0
        self.compressor = zstandard.ZstdCompressor(level=3)
        self.written = 0

    def add(self, digest: str, data: bytes) -> None:
        frame = self.compressor.compress(data)
        self.rows.append(f"{digest} {self.size} {len(frame)}")
        self.buffer.append(frame)
        self.size += len(frame)
        if self.size >= SEGMENT:
            self.close()

    def close(self) -> None:
        if not self.rows:
            return
        name = f"{self.run}-{self.number:04d}"
        _write(self.directory / f"{name}.zst", b"".join(self.buffer))
        _write(self.directory / f"{name}.idx", ("\n".join(self.rows) + "\n").encode("utf-8"))
        self.written += self.size
        self.number += 1
        self.buffer, self.rows, self.size = [], [], 0


def _chunks(path: Path, size: int, lines: bool) -> Iterable[bytes]:
    """The first ``size`` bytes in chunks; with ``lines``, cut after the last complete line."""
    left = size
    with open(path, "rb") as handle:
        while left > 0:
            data = handle.read(min(CHUNK, left))
            if not data:
                raise StateBackupError("shorter than when it was listed")
            left -= len(data)
            if left == 0 and lines and not data.endswith(b"\n"):
                data = data[: data.rfind(b"\n") + 1]
                if not data:
                    return
            yield data


def _snapshot(path: Path, scratch: Path) -> Path:
    copy = scratch / "snapshot.sqlite"
    source = sqlite3.connect(f"{path.resolve().as_uri()}?mode=ro", uri=True)
    try:
        target = sqlite3.connect(copy)
        try:
            source.backup(target)
        finally:
            target.close()
    finally:
        source.close()
    return copy


def losses(before: dict[str, list[Any]], now: dict[str, list[Any]]) -> list[str]:
    """What the source held at the run before and no longer holds: a vanished file outside :data:`REMOVABLE`, or a ``.jsonl``
    table that became shorter. The earlier manifests still restore it; nothing else says that it is gone."""
    out = [f"{k}: vanished" for k in set(before) - set(now)
           if not k.startswith(REMOVABLE) and k.rsplit("/", 1)[-1] not in REMOVABLE_NAMES]
    out += [f"{k}: shorter ({before[k][0]} -> {now[k][0]} bytes)" for k in set(before) & set(now)
            if k.endswith(".jsonl") and now[k][0] < before[k][0]]
    return sorted(out)


LOSSES = "losses.json"


def read_losses(target: Path) -> dict[str, Any]:
    """``{"open": {path: {...}}, "acknowledged": [...]}`` of a target. A loss stays open until the source holds the file again
    or a person acknowledges it: one red run would be overwritten by the next green one."""
    path = Path(target) / LOSSES
    if not path.is_file():
        return {"open": {}, "acknowledged": []}
    return json.loads(path.read_text(encoding="utf-8"))


def _write_losses(target: Path, document: dict[str, Any]) -> None:
    _write(Path(target) / LOSSES, json.dumps(document, indent=1, sort_keys=True).encode("utf-8"))


def acknowledge(target: Path, paths: list[str] | None, reason: str) -> dict[str, Any]:
    """A person states that open losses are accepted (all of them with ``paths=None``). Nothing is removed: the entry moves to
    ``acknowledged`` with the reason, and the earlier manifests still restore the file."""
    if not reason.strip():
        raise StateBackupError("an acknowledgement states its reason")
    with exclusive(Path(target), "state backup"):
        document = read_losses(target)
        wanted = sorted(document["open"]) if paths is None else paths
        unknown = [p for p in wanted if p not in document["open"]]
        if unknown:
            raise StateBackupError(f"no open loss of that name: {unknown[:3]}")
        for p in wanted:
            document["acknowledged"].append({"path": p, **document["open"].pop(p), "acknowledged_at":
                                             _now().isoformat(timespec="seconds"), "reason": reason.strip()})
        _write_losses(target, document)
    return {"acknowledged": len(wanted), "open": len(document["open"])}


def run(source: Path, target: Path, *, progress: Callable[[str], None] | None = None) -> dict[str, Any]:
    """One incremental run. A file that cannot be read is named in ``errors`` and taken at the next run."""
    source, target = Path(source), Path(target)
    if not source.is_dir():
        raise StateBackupError("the source is no directory")
    if target.resolve().is_relative_to(source.resolve()):
        raise StateBackupError("the target lies inside the source")
    started = time.perf_counter()
    for directory in ("segments", "manifests"):
        (target / directory).mkdir(parents=True, exist_ok=True)
    with exclusive(target, "state backup"), tempfile.TemporaryDirectory() as scratch:
        before, previous, depth = listing(target)
        index = chunk_index(target)
        name = _stamp()
        segments = _Segments(target, name)
        now: dict[str, list[Any]] = {}
        errors: list[str] = []
        read_files = read_bytes = 0
        for relative, size, mtime in walk(source):
            known = before.get(relative)
            if known is not None and all(c in index for c in known[2]):
                age_ok = relative in WEEKLY and time.time_ns() - known[1] < WEEKLY[relative] * 86400 * 10**9
                if age_ok or (known[1] == mtime and known[0] == size):
                    now[relative] = known
                    continue
            try:
                path = source / relative
                if relative in WEEKLY:
                    path = _snapshot(path, Path(scratch))
                    size = path.stat().st_size
                chunks, stored, pending = [], 0, {}
                for data in _chunks(path, size, relative.endswith(".jsonl")):
                    digest = hashlib.sha256(data).hexdigest()
                    if digest not in index and digest not in pending:
                        pending[digest] = True
                        segments.add(digest, data)
                    chunks.append(digest)
                    stored += len(data)
                index.update({digest: ("", 0, 0) for digest in pending})
                now[relative] = [stored, mtime, chunks]
                read_files += 1
                read_bytes += stored
                if progress and read_files % 20000 == 0:
                    progress(f"{read_files} files, {read_bytes / 1e9:.1f} GB read")
            except (OSError, sqlite3.Error, StateBackupError) as error:
                errors.append(f"{relative}: {type(error).__name__}: {str(error)[:120]}")
                if known is not None:
                    now[relative] = known
        segments.close()
        whole = previous is None or depth >= FULL_EVERY
        base = None if whole else manifests(target)[-1].name[: -len(".json.zst")]
        lost = losses(before, now)
        record = read_losses(target)
        for entry in lost:
            key, kind = entry.rsplit(": ", 1)
            record["open"].setdefault(key, {"what": kind, "bytes_before": before[key][0], "since_run": name})
        for key, entry in list(record["open"].items()):                              # back again: no longer a loss
            if key in now and now[key][0] >= entry["bytes_before"]:
                del record["open"][key]
        if record["open"] or (target / LOSSES).is_file():
            _write_losses(target, record)                # before the manifest: an interrupted run finds the loss again
        document = {
            "schema": SCHEMA, "at": _now().isoformat(timespec="seconds"), "base": base, "lost": lost,
            "changed": now if whole else {k: v for k, v in now.items() if before.get(k) != v},
            "removed": [] if whole else sorted(set(before) - set(now)),
            "files": len(now), "bytes": sum(v[0] for v in now.values()), "errors": errors,
            "excluded": EXCLUDED, "seconds": round(time.perf_counter() - started, 1),
        }
        _write(target / "manifests" / f"{name}.json.zst",
               zstandard.ZstdCompressor(level=6).compress(json.dumps(document, separators=(",", ":")).encode("utf-8")))
    return {"run": name, "files": document["files"], "bytes": document["bytes"], "read_files": read_files,
            "read_bytes": read_bytes, "stored_bytes": segments.written, "errors": len(errors), "first_errors": errors[:5],
            "lost": len(record["open"]), "first_lost": [f"{k}: {v['what']}" for k, v in sorted(record["open"].items())[:10]],
            "newly_lost": len(lost), "seconds": document["seconds"]}


def mirror(target: Path, second: Path, *, hold: Callable[[], str | None] | None = None,
           max_bytes_per_second: int | None = None) -> dict[str, Any]:
    """Copy what ``second`` lacks (segments and indexes first, manifests last) and read each file back. ``hold`` is asked
    before every file; what is left is copied by the next call.

    Segments, indexes and manifests are written once. A file the second copy holds in **another size** is therefore damage of
    one of the two and is never overwritten -- the first copy may be the damaged one. It is named in ``conflicts`` and left to a
    person (:func:`verify` on either copy tells which one holds its digests)."""
    target, second = Path(target), Path(second)
    for directory in ("segments", "manifests"):
        (second / directory).mkdir(parents=True, exist_ok=True)
    wanted = [p for p in sorted((target / "segments").iterdir()) if p.suffix in (".zst", ".idx")] + manifests(target)
    missing, conflicts = [], []
    for path in wanted:
        other = second / path.relative_to(target)
        if not other.is_file():
            missing.append((path, other))
        elif other.stat().st_size != path.stat().st_size:
            conflicts.append(f"{path.relative_to(target).as_posix()}: {path.stat().st_size} bytes on the first copy, "
                             f"{other.stat().st_size} on the second")
    copied = bytes_copied = 0
    why = None
    with exclusive(second, "state backup mirror"):
        for path, other in missing:
            why = hold() if hold else None
            if why:
                break
            started = time.perf_counter()
            data = path.read_bytes()
            _write(other, data)
            copied += 1
            bytes_copied += len(data)
            if max_bytes_per_second:
                time.sleep(max(0.0, len(data) / max_bytes_per_second - (time.perf_counter() - started)))
    return {"missing_before": len(missing), "copied": copied, "bytes": bytes_copied, "left": len(missing) - copied,
            "held": why, "conflicts": conflicts, "complete": len(missing) == copied and not conflicts}


def verify(target: Path, *, max_age_days: int = VERIFY_DAYS, hold: Callable[[], str | None] | None = None) -> dict[str, Any]:
    """Re-read the segments that were never verified or longer ago than ``max_age_days``, every chunk against its digest.
    The date of each verified segment is kept in ``verified.json``; an interrupted call keeps what it verified."""
    target = Path(target)
    state_path = target / "verified.json"
    with exclusive(target, "state backup verify"):
        state = json.loads(state_path.read_text(encoding="utf-8")) if state_path.is_file() else {}
        decompressor = zstandard.ZstdDecompressor()
        checked, damaged, why = 0, [], None
        names = [p.name[:-4] for p in sorted((target / "segments").glob("*.idx"))]
        # EXPECTED against PRESENT, not the present segments against themselves: a segment once verified that is gone, and a
        # chunk the newest manifest lists that no index holds (a segment gone before it was ever verified)
        there = {n for n in names if (target / "segments" / f"{n}.zst").is_file()}
        damaged += [f"{n}: segment or index is gone" for n in sorted(set(state) - there)]
        index = chunk_index(target)
        unbacked = sorted(k for k, v in listing(target)[0].items() if any(c not in index for c in v[2]))
        if unbacked:
            damaged.append(f"{len(unbacked)} listed file(s) have a chunk no index holds, e.g. {unbacked[0]}")
        due = [n for n in names if n not in state or (_now() - datetime.fromisoformat(state[n])).days >= max_age_days]
        for name in sorted(due, key=lambda n: state.get(n, "")):
            why = hold() if hold else None
            if why:
                break
            try:
                with open(target / "segments" / f"{name}.zst", "rb") as handle:
                    for line in (target / "segments" / f"{name}.idx").read_text(encoding="utf-8").splitlines():
                        digest, offset, length = line.split()
                        handle.seek(int(offset))
                        if hashlib.sha256(decompressor.decompress(handle.read(int(length)))).hexdigest() != digest:
                            raise StateBackupError("a chunk does not have its content")
                state[name] = _now().isoformat(timespec="seconds")
            except (OSError, ValueError, zstandard.ZstdError, StateBackupError) as error:
                damaged.append(f"{name}: {str(error)[:120]}")
                state.pop(name, None)
            checked += 1
            _write(state_path, json.dumps(state, sort_keys=True).encode("utf-8"))
    return {"segments": len(names), "due": len(due), "checked": checked, "damaged": damaged, "held": why,
            "unverified": len([n for n in names if n not in state])}


def restore(target: Path, to: Path, *, manifest: str | None = None, prefix: str = "") -> dict[str, Any]:
    """Write the files of a run into an empty or new directory, every chunk against its digest."""
    target, to = Path(target), Path(to)
    if to.exists() and any(to.iterdir()):
        raise StateBackupError("restore writes into an empty directory only")
    files, document, _ = listing(target, manifest)
    if document is None:
        raise StateBackupError("there is no manifest")
    index = chunk_index(target)
    wanted = {k: v for k, v in files.items() if k.startswith(prefix)}
    # in the order of the segments, so that each is read once from front to back
    order = sorted(wanted, key=lambda k: index.get(wanted[k][2][0], ("", 0, 0))[:2] if wanted[k][2] else ("", 0))
    decompressor = zstandard.ZstdDecompressor()
    handles: dict[str, Any] = {}
    failed, total = [], 0
    try:
        for relative in order:
            size, _mtime, chunks = wanted[relative]
            path = to / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            written = 0
            with open(path, "wb") as out:
                for digest in chunks:
                    if digest not in index:
                        failed.append(f"{relative}: chunk missing")
                        break
                    segment, offset, length = index[digest]
                    if segment not in handles:
                        if len(handles) >= 32:
                            handles.pop(next(iter(handles))).close()
                        handles[segment] = open(target / "segments" / f"{segment}.zst", "rb")
                    handles[segment].seek(offset)
                    try:
                        data = decompressor.decompress(handles[segment].read(length))
                    except zstandard.ZstdError:
                        data = None
                    if data is None or hashlib.sha256(data).hexdigest() != digest:
                        failed.append(f"{relative}: chunk damaged")
                        break
                    out.write(data)
                    written += len(data)
            if written != size:
                failed.append(f"{relative}: {written} of {size} bytes")
            total += written
    finally:
        for handle in handles.values():
            handle.close()
    return {"files": len(wanted), "bytes": total, "failed": failed[:20], "failures": len(failed)}


def compare(restored: Path, source: Path, target: Path, *, manifest: str | None = None) -> dict[str, Any]:
    """A restore proof: every restored file byte for byte against the source file, where the source still has the listed size
    and time (else it is counted as changed since the run)."""
    files, _document, _ = listing(Path(target), manifest)
    equal, different, changed = 0, [], 0
    for relative, (size, mtime, _chunks_) in files.items():
        original = Path(source) / relative
        try:
            status = original.stat()
        except FileNotFoundError:
            changed += 1
            continue
        if relative in WEEKLY or status.st_mtime_ns != mtime or status.st_size != size:
            changed += 1
            continue
        with open(original, "rb") as a, open(Path(restored) / relative, "rb") as b:
            while True:
                left, right = a.read(CHUNK), b.read(CHUNK)
                if left != right:
                    different.append(relative)
                    break
                if not left:
                    equal += 1
                    break
    return {"listed": len(files), "equal": equal, "changed_since_the_run": changed, "different": different[:20],
            "differences": len(different)}


def status(target: Path, second: Path | None = None) -> dict[str, Any]:
    target = Path(target)
    paths = manifests(target)
    if not paths:
        return {"runs": 0}
    document = _load(paths[-1])
    out = {"runs": len(paths), "last_run": document["at"], "files": document["files"], "bytes": document["bytes"],
           "errors": len(document["errors"]), "lost": len(read_losses(target)["open"]),
           "stored_bytes": sum(p.stat().st_size for p in (target / "segments").glob("*.zst")),
           "age_hours": round((_now() - datetime.fromisoformat(document["at"])).total_seconds() / 3600, 1),
           "free_bytes": shutil.disk_usage(target).free}
    if second is not None:
        try:
            there = manifests(Path(second))
            out["mirror_last_run"] = _load(there[-1])["at"] if there else None
            out["mirror_behind_runs"] = len(paths) - len(there)
        except OSError:
            out["mirror_last_run"] = "unreachable"
    return out
