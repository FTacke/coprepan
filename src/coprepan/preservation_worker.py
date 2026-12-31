"""The preservation worker (offline, activated by nothing): the share I/O of preserving sealed packs, taken out of the intake cycle.

Why (``docs/intake/preservation_async_design_2026-12-19.md``): in ``in7-20261218-24h`` the controller preserved packs itself, in front of
a cycle's requests (``intake-controller/5``). Each pack is two promotions and two re-reads past the client cache on a share that costs
about 260 ms per small file; the backlog of a night window (512 packs, 28-35 s a pack) held three cycles for 4.4 hours without one item
request. The design this module started from was prepared by the session ``COPREPAN_Dataset_Korrespondenz`` on 2026-12-18
(``docs/plans/PRESERVATION_WORKER_DESIGN_2026-12-18.md``, branch ``perf/preservation-worker-2026-12-18``); its receipt idea (the
controller stays the ledger's only writer) is kept. What is added here: a persistent hand-over **inbox** (the worker never reads the
ledger), one owner for every file, a worker lifetime lock and a liveness probe, the worker's own hourly budgets and cache warm-up, the
outage spool during a hold, and a time-bounded apply step.

Ownership (every mutable file has exactly one writer)::

    <runtime>/work/preservation_worker/
        inbox/<pack>.json        controller   written once when it seals a pack (``handover``); settled to applied/ by ``reconcile``
        receipts/<pack>.json     worker       written once, after both masters were re-read on the share past the client cache
        status.json              worker       budgets, refused packs, the last steps, the manifest cache state, the heartbeat
        applied/  rejected/      controller   a receipt or inbox entry moves here (never deleted)
        .writer.lock             worker       held for the whole life of a worker process (the liveness probe tries it)

* **The worker** (:func:`run_loop`, :func:`run_step`) reads only the inbox and the sealed packs of the workspace. It promotes pack and
  index with the unchanged :func:`preservation.promote`, re-reads both masters past the cache with the unchanged
  :func:`preservation.verify_master` (what ``core_pipeline._confirm_preserved`` does), and writes one **receipt** per pack. It never
  reads or appends to the ledger, never takes the workspace writer lock, never writes identity or layers, and never deletes anything.
  Killed at any point it leaves nothing or a complete receipt (the promotion is repeatable and recognises its own result).
* **The controller** (the ledger's one writer, CPD-0009, CPD-0037) hands a sealed pack over (:func:`seal_for_worker`), and applies
  receipts (:func:`apply_receipts`): a receipt that still matches the sealed pack in the workspace and the manifest copy the worker bound
  turns the pack's fetches ``RAW_PRESERVED`` and returns the shape ``canary_driver._preserve`` returns, so the existing derivation
  takes it unchanged. No contact with the share is needed for that. A receipt that does not match is moved to ``rejected/``, never
  deleted, and its pack is back in the queue.

Receipts, inbox and status are ``.json`` files in ``work``, a directory the workspace checks never read as acquisition record
(``recovery.NOT_THE_ACQUISITIONS``).

Not decided here (operator): activation, the scheduling of a worker process, any budget beyond ``config/resource_policy.json``.
"""

from __future__ import annotations

import json
import os
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Iterable, Mapping, Sequence

from . import core_pipeline, naming, outage_spool, pack, preservation, preserved_index
from .canonical import record_json, sha256_file, write_bytes_atomic, write_bytes_exclusive
from .exclusive import WorkspaceBusy, exclusive, writes_workspace
from .identity import format_instant
from .storage_roots import StorageRefusal

RECEIPT_SCHEMA = naming.schema_id("preservation-receipt", 1)
HANDOVER_SCHEMA = naming.schema_id("preservation-handover", 1)
STATUS_SCHEMA = naming.schema_id("preservation-worker-status", 1)
WORKER_VERSION = "preservation-worker/2"
WORKER_DIRECTORY = ("work", "preservation_worker")
INBOX, RECEIPTS, APPLIED, REJECTED, STATUS_FILE, STOP_FILE = "inbox", "receipts", "applied", "rejected", "status.json", "STOP"
AREAS = (core_pipeline.AREA_PACKS, core_pipeline.AREA_INDEXES)
#: how much of the step history the status file keeps
HISTORY = 20


class HandoverConflict(RuntimeError):
    """An inbox entry for this pack stands and names other bytes. Never overwritten, never guessed."""


# --- paths and names ---------------------------------------------------------------------------------------------


def worker_directory(workspace: core_pipeline.Workspace) -> Path:
    return Path(workspace.root).joinpath(*WORKER_DIRECTORY)


def _entry_path(workspace: core_pipeline.Workspace, where: str, pack_id: str) -> Path:
    return worker_directory(workspace) / where / f"{preservation._object_id(pack_id)}.json"


def receipt_path(workspace: core_pipeline.Workspace, pack_id: str) -> Path:
    return _entry_path(workspace, RECEIPTS, pack_id)


def inbox_path(workspace: core_pipeline.Workspace, pack_id: str) -> Path:
    return _entry_path(workspace, INBOX, pack_id)


def _age_key(identifier: str) -> tuple[str, str, str]:
    """Oldest first, the order the controller's catch-up uses (day, sequence, id)."""
    return identifier.rsplit("-", 2)[-2], identifier.rsplit("-", 2)[-1], identifier


def _names(directory: Path) -> list[str]:
    if not directory.is_dir():
        return []
    with os.scandir(directory) as entries:
        return sorted((e.name[:-5] for e in entries if e.name.endswith(".json") and e.is_file()), key=_age_key)


def _read_json(path: Path) -> dict[str, Any] | None:
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return doc if isinstance(doc, dict) else None


#: Waits between the attempts to read a file another process has just published (Windows: ``PermissionError`` while the publisher, a
#: virus scanner or an indexer still holds it). Found by the two-process test: a receipt was refused as unreadable the moment it appeared.
READ_RETRY_SECONDS = (0.02, 0.05, 0.1, 0.2, 0.4)


def _read_settled(path: Path, sleep: Callable[[float], None] = time.sleep) -> tuple[dict[str, Any] | None, str | None]:
    """``(document, None)``; ``(None, "busy")`` when the file cannot be opened even after the retries (not a verdict on it: it is left
    where it is); ``(None, "damaged")`` when it opened and is not a JSON object (published atomically, so that is not a half-written file)."""
    for wait in (*READ_RETRY_SECONDS, None):
        try:
            text = path.read_text(encoding="utf-8")
        except FileNotFoundError:
            return None, "busy"
        except OSError:
            if wait is None:
                return None, "busy"
            sleep(wait)
            continue
        try:
            doc = json.loads(text)
        except ValueError:
            return None, "damaged"
        return (doc, None) if isinstance(doc, dict) else (None, "damaged")
    return None, "busy"


def _move(workspace: core_pipeline.Workspace, path: Path, destination: str, *, suffix: str = "",
          sleep: Callable[[float], None] = time.sleep) -> bool:
    """File ``path`` away. ``False`` when somebody still has it open after the retries (Windows refuses to move an open file, e.g. an
    inbox entry the worker process is reading): it stays where it is and a later pass files it."""
    target = worker_directory(workspace) / destination
    target.mkdir(parents=True, exist_ok=True)
    name = path.name if not suffix else path.name[: -len(".json")] + suffix + ".json"
    final, count = target / name, 1
    while final.exists():                                  # nothing already filed away is ever replaced: a second record gets a number
        count += 1
        final = target / f"{name[: -len('.json')]}.{count}.json"
    for wait in (*READ_RETRY_SECONDS, None):
        try:
            os.replace(path, final)
            return True
        except PermissionError:
            if wait is None:
                break
            sleep(wait)
    return False


# --- liveness: one worker at a time, and a probe that does not disturb it ------------------------------------------


def worker_alive(workspace: core_pipeline.Workspace) -> bool:
    """Whether a worker process holds its lifetime lock now. Asked by trying the lock on a **new** descriptor and releasing it at
    once, so it holds across processes (and across two holders in one process). No lock file is removed, nothing is written but
    the empty lock file itself, and no process id is recorded: when the worker dies, however it dies, the system releases it."""
    from .exclusive import LOCK_NAME, _lock

    directory = worker_directory(workspace)
    directory.mkdir(parents=True, exist_ok=True)
    descriptor = os.open(directory / LOCK_NAME, os.O_RDWR | os.O_CREAT | getattr(os, "O_BINARY", 0))
    try:
        try:
            _lock(descriptor)
        except OSError:
            return True
        return False
    finally:
        os.close(descriptor)


def stop_requested(workspace: core_pipeline.Workspace) -> bool:
    return (worker_directory(workspace) / STOP_FILE).exists()


# --- status (the worker's own file) ------------------------------------------------------------------------------------


def read_status(workspace: core_pipeline.Workspace) -> dict[str, Any]:
    doc = _read_json(worker_directory(workspace) / STATUS_FILE)
    if doc is None or doc.get("schema") != STATUS_SCHEMA:
        return {"schema": STATUS_SCHEMA, "refused": {}, "last_step": None, "history": [], "catch_up_hour": {}, "cache_warm_hour": {},
                "manifest_cache": None, "heartbeat_at": None}
    return doc


def _write_status(workspace: core_pipeline.Workspace, status: Mapping[str, Any]) -> None:
    directory = worker_directory(workspace)
    directory.mkdir(parents=True, exist_ok=True)
    write_bytes_atomic(directory / STATUS_FILE, record_json(dict(status)))


def _hour_left(status: dict[str, Any], key: str, now: datetime, limit: int) -> int:
    """What is left of an hourly budget kept in the worker's status file (a restart does not refill it)."""
    hour = now.strftime("%Y-%m-%dT%H")
    bucket = status.get(key) or {}
    if bucket.get("hour") != hour:
        bucket = {"hour": hour, "used": 0}
    status[key] = bucket
    return max(0, limit - int(bucket.get("used") or 0))


def _spend(status: dict[str, Any], key: str, amount: int) -> None:
    status[key]["used"] = int(status[key].get("used") or 0) + amount


def summary(workspace: core_pipeline.Workspace) -> dict[str, Any]:
    """What an operator or the controller reads without any contact: the queue, the receipts waiting, the last step, whether alive."""
    status = read_status(workspace)
    directory = worker_directory(workspace)
    inbox, receipts = set(_names(directory / INBOX)), set(_names(directory / RECEIPTS))
    last = status.get("last_step") or {}
    return {"alive": worker_alive(workspace), "inbox": len(inbox), "receipts_waiting": len(receipts), "to_do": len(inbox - receipts - set(status.get("refused") or {})),
            "refused": len(status.get("refused") or {}), "heartbeat_at": status.get("heartbeat_at"), "last_step_at": last.get("at"),
            "last_stopped_because": last.get("stopped_because"), "manifest_cache": status.get("manifest_cache")}


# --- the controller's local step: seal and hand over ------------------------------------------------------------------


def handover(workspace: core_pipeline.Workspace, identifier: str, manifest: Mapping[str, Any], *, now: datetime) -> str:
    """Write the inbox entry of a sealed pack, once. Idempotent: the same bytes give ``"present"``; other bytes raise
    :class:`HandoverConflict`. Local; the controller (the inbox's one writer) calls it after the ledger says ``PRESERVATION_PENDING``."""
    path = inbox_path(workspace, identifier)
    index_path = workspace.packs / f"{identifier}.index.jsonl"
    entry = {"schema": HANDOVER_SCHEMA, "pack_id": identifier, "outlet_id": pack.pack_outlet(identifier), "pack_sha256": manifest["pack_sha256"],
             "pack_bytes": manifest["pack_size_bytes"], "index_sha256": manifest["index_sha256"], "index_bytes": index_path.stat().st_size,
             "handed_over_at": format_instant(now)}
    try:
        write_bytes_exclusive(path, record_json(entry))
    except FileExistsError:
        standing = _read_json(path) or {}
        if (standing.get("pack_sha256"), standing.get("index_sha256")) != (entry["pack_sha256"], entry["index_sha256"]):
            raise HandoverConflict(f"{identifier}: an inbox entry for other bytes stands") from None
        return "present"
    return "written"


@writes_workspace("seal packs for the preservation worker")
def seal_for_worker(workspace: core_pipeline.Workspace, identifiers: Sequence[str], *, now: datetime, ledger: Any = None) -> dict[str, Any]:
    """What the controller does instead of promoting: seal each pack, bring its fetches to ``PRESERVATION_PENDING`` and hand it over,
    all local. No contact with the share. The result has the shape of ``canary_driver._preserve`` (every pack honestly pending, in the
    workspace). Repeatable at every point: sealing, each ledger transition and the hand-over recognise their own state."""
    out: dict[str, Any] = {}
    for identifier in identifiers:
        manifest, _ledger, _fetch_ids = core_pipeline._seal_and_mark_pending(workspace, identifier, now, ledger=ledger)
        handover(workspace, identifier, manifest, now=now)
        out[identifier] = {"state": preservation.STATE_PENDING, "route": core_pipeline.ROUTE_WORKSPACE,
                           "pending_location": "WORKSPACE", "reason": "handed to the preservation worker"}
    return out


def reconcile(workspace: core_pipeline.Workspace, pending: Iterable[str], *, now: datetime, outlets: Iterable[str] | None = None) -> dict[str, Any]:
    """Make the inbox say what the ledger says (the controller's, after it read **every** pending pack): a pending sealed pack without
    an entry gets one (a process died between the transition and the hand-over, or the pack was left by an earlier run), but only
    for ``outlets`` when given (a pack of any other outlet, e.g. a deferred qualification pack, is under its own gates and is not
    taken); an entry whose pack is no longer pending (preserved inline, or its receipt applied) is settled to ``applied/``, with its
    receipt if one stands. Nothing is deleted. Idempotent."""
    pending = set(pending)
    wanted = None if outlets is None else set(outlets)
    out: dict[str, Any] = {"handed_over": [], "settled": [], "conflicts": {}}
    entries = set(_names(worker_directory(workspace) / INBOX))
    for identifier in sorted(pending, key=_age_key):
        if preservation._object_id(identifier) in entries or (wanted is not None and pack.pack_outlet(identifier) not in wanted):
            continue
        try:
            manifest = pack.verify_sealed(workspace.packs, identifier)
            if handover(workspace, identifier, manifest, now=now) == "written":
                out["handed_over"].append(identifier)
        except (pack.PackError, OSError) as error:
            out["conflicts"][identifier] = f"{type(error).__name__}: {str(error)[:200]}"
        except HandoverConflict as error:
            out["conflicts"][identifier] = str(error)
    wanted = {preservation._object_id(p) for p in pending}
    for name in sorted(entries - wanted):
        path = worker_directory(workspace) / INBOX / f"{name}.json"
        stale = worker_directory(workspace) / RECEIPTS / f"{name}.json"
        if stale.exists():
            _move(workspace, stale, APPLIED, suffix=".settled")
        if _move(workspace, path, APPLIED, suffix=".inbox"):
            out["settled"].append(name)
    return out


# --- the worker: share I/O, no ledger ---------------------------------------------------------------------------------------


def queue(workspace: core_pipeline.Workspace, *, skip: Iterable[str] = ()) -> list[str]:
    """What the worker still has to do, oldest first: inbox entries without a receipt waiting to be applied, except ``skip``
    (the packs refused for their content). From the worker's own directory alone: no ledger read."""
    directory = worker_directory(workspace)
    done, skipped = set(_names(directory / RECEIPTS)), set(skip)
    return [name for name in _names(directory / INBOX) if name not in done and name not in skipped]


def preserve_to_receipt(workspace: core_pipeline.Workspace, identifier: str, *, root: Path, now: datetime, use_cache: bool = True,
                        perf: Callable[[], float] = time.monotonic) -> dict[str, Any]:
    """Promote one handed-over pack and its index, re-read both masters past the client cache, and write its receipt. Repeatable.

    The sealed pack in the workspace must be the one the inbox entry names. Raises :class:`preservation.ContentRefusal` (hash mismatch,
    identity conflict: never retried here) or :class:`preservation.PreservationError` (an I/O cause is kept as ``__cause__``). The
    ledger is not touched."""
    handed, trouble = _read_settled(inbox_path(workspace, identifier))
    if trouble == "busy":                                                    # not a verdict on the pack: the step ends, the next one tries again
        raise preservation.PreservationError(f"{identifier}: the inbox entry cannot be opened just now")
    manifest = pack.verify_sealed(workspace.packs, identifier)               # local: the sealed pack still hashes to its manifest
    if handed is None or (handed.get("pack_sha256"), handed.get("index_sha256")) != (manifest["pack_sha256"], manifest["index_sha256"]):
        raise preservation.IdentityConflict(f"{identifier}: the sealed pack is not the one the inbox entry names")
    objects = core_pipeline._pack_objects(workspace, identifier, manifest)
    index = core_pipeline.content_index(workspace, root) if use_cache else None
    timings: dict[str, float] = {}
    started = perf()
    for item in objects:
        preservation.promote(item["source"], root=root, area=item["area"], object_id=item["object_id"],
                             relative_path=item["relative_path"], declared_sha256=item["declared_sha256"], details=item["details"],
                             now=now, content_index=index)
    timings["promote"] = perf() - started
    started = perf()
    for area in AREAS:
        if not preservation.verify_master(root, area, identifier):
            raise preservation.PreservationError(f"{identifier}: promoted {area} master does not verify")
    timings["reread"] = perf() - started
    masters: dict[str, Any] = {}
    for area in AREAS:
        held = preservation.read_manifest(root, area, identifier)
        masters[area] = {"relative_path": held["relative_path"], "sha256": held["sha256"], "size_bytes": held["size_bytes"],
                         "manifest_sha256": sha256_file(root / preservation.manifest_relative_path(area, identifier))[0]}
    receipt = {"schema": RECEIPT_SCHEMA, "pack_id": identifier, "pack_sha256": manifest["pack_sha256"], "index_sha256": manifest["index_sha256"],
               "target_id": index.target_id if index is not None else None, "masters": masters, "verified_at": format_instant(now),
               "verified_by": WORKER_VERSION, "masters_reread_past_the_client_cache": True,
               "seconds": {k: round(v, 3) for k, v in timings.items()}}
    path = receipt_path(workspace, identifier)
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        write_bytes_exclusive(path, record_json(receipt))
    except FileExistsError:
        standing = _read_json(path) or {}
        if (standing.get("pack_sha256"), standing.get("masters")) != (receipt["pack_sha256"], receipt["masters"]):
            raise preservation.IdentityConflict(f"{identifier}: a receipt for other bytes stands") from None
        receipt = standing
    return receipt


def warm_cache(workspace: core_pipeline.Workspace, root: Path, status: dict[str, Any], now: datetime, *, reads_per_hour: int) -> dict[str, Any]:
    """The bounded warm-up of the manifest cache (CPD-0035), the worker's own: while the cache of the target lacks manifests, at most
    ``reads_per_hour`` reads, counted in the status file. It happens here, in the worker's time, never in a cycle's. A cache that a
    check found complete is looked at again only when the last look is an hour old."""
    known = status.get("manifest_cache") or {}
    if known.get("missing") == 0 and known.get("checked_hour") == now.strftime("%Y-%m-%dT%H"):
        return {"read": 0, "skipped": "complete"}
    budget = _hour_left(status, "cache_warm_hour", now, reads_per_hour)
    cache = core_pipeline.content_index(workspace, root)
    if cache is None:
        return {"read": 0, "skipped": "no identity marker on the root"}
    done = preserved_index.warm(cache, root, AREAS, max_reads=budget)
    _spend(status, "cache_warm_hour", done["read"])
    status["manifest_cache"] = {"missing": done["missing"], "checked_at": format_instant(now), "checked_hour": now.strftime("%Y-%m-%dT%H"),
                                "read_this_hour": status["cache_warm_hour"]["used"]}
    return done


def spool_held(workspace: core_pipeline.Workspace, identifiers: Sequence[str], *, spool_root: Callable[[], Path] | None,
               spool_policy: outage_spool.SpoolPolicy | None, now: datetime, reason: str, max_packs: int) -> dict[str, Any]:
    """While the share must not be contacted (a quiet window, a back-off), keep the protection the inline path gave: a verified copy of
    the pack and its index in the spool (CPD-0015, CPD-0051), **without any contact with the share**. A spool that is away or full
    leaves the pack in the workspace, pending (contract P4/P5). Writes nothing to the ledger; idempotent per object."""
    out: dict[str, Any] = {"spooled": [], "not_spooled": None, "already_dual": 0}
    if spool_root is None or spool_policy is None:
        out["not_spooled"] = "no spool configured"
        return out
    try:
        directory = spool_root()
    except (StorageRefusal, OSError) as error:
        out["not_spooled"] = f"spool unavailable: {type(error).__name__}"
        return out
    names = _spooled_record_names(directory)             # one directory listing; no record is read and no copy_state runs per pack
    for identifier in identifiers:
        # CPD-0068: a pack whose two spool records (pack and index) already exist by name is treated as spooled: over a multi-day outage
        # with thousands of dual packs a walk with a manifest read and two stats per pack costs >100k file operations per held step.
        # ``spool_object`` stays idempotent and the full verification (``local_first.copy_state``) happens where a local unit is
        # published. The step spools the first ``max_packs`` packs that are *not yet* spooled, so successive held steps cover the queue.
        if len(out["spooled"]) >= max_packs:
            break
        if _has_both_records(names, identifier):
            out["already_dual"] += 1
            continue
        try:
            manifest = pack.verify_sealed(workspace.packs, identifier)
            for item in core_pipeline._pack_objects(workspace, identifier, manifest):
                outage_spool.spool_object(item["source"], spool_root=directory, policy=spool_policy, reason=reason, area=item["area"],
                                          object_id=item["object_id"], relative_path=item["relative_path"],
                                          declared_sha256=item["declared_sha256"], details=item["details"], now=now)
            out["spooled"].append(identifier)
        except outage_spool.SpoolCapacityExceeded as refusal:
            out["not_spooled"] = f"spool full: {refusal}"
            break
        except (StorageRefusal, OSError, pack.PackError) as error:
            out["not_spooled"] = f"spool: {type(error).__name__}"
            break
        except preservation.ContentRefusal as error:
            out["not_spooled"] = f"spool refused the content of {identifier}: {type(error).__name__}"
            break
    return out


def _spooled_record_names(spool_root: Path) -> set[str]:
    """The file names under ``<spool>/state/pending`` (one listing, nothing read)."""
    directory = spool_root / "state" / "pending"
    if not directory.is_dir():
        return set()
    with os.scandir(directory) as entries:
        return {e.name for e in entries if e.name.endswith(".json")}


def _has_both_records(names: set[str], identifier: str) -> bool:
    """Both records of a pack by name: ``<area>--<id>.json`` for each area; a legacy ``<id>.json`` (one record, area unknown) stands for
    the one area whose named record is missing."""
    object_id = preservation._object_id(identifier)
    present = sum(outage_spool.record_name(area, object_id) in names for area in AREAS)
    return present == len(AREAS) or (present == len(AREAS) - 1 and f"{object_id}.json" in names)


def _has_receipt(workspace: core_pipeline.Workspace, identifier: str) -> bool:
    """Whether the worker issued a receipt for the pack that is still waiting (``receipts/``) or was applied to the ledger
    (``applied/<id>.json``; ``applied/<id>.settled.json`` is a receipt the controller found already superseded). Names only, no read."""
    directory = worker_directory(workspace)
    name = preservation._object_id(identifier)
    return any((directory / where / f"{name}{suffix}.json").is_file() for where, suffix in ((RECEIPTS, ""), (APPLIED, ""), (APPLIED, ".settled")))


def _spooled_object_ids(spool_root: Path) -> set[str]:
    """The pack ids that have a pending spool record, from the record file names alone (``<area>--<id>.json``; a legacy record is
    ``<id>.json``): no record is read."""
    directory = spool_root / "state" / "pending"
    if not directory.is_dir():
        return set()
    with os.scandir(directory) as entries:
        return {e.name[:-5].split("--", 1)[-1] for e in entries if e.name.endswith(".json") and e.is_file()}


def spool_release(workspace: core_pipeline.Workspace, preservation_root: Callable[[], Path], *, spool_root: Callable[[], Path] | None,
                  now: datetime, max_objects: int) -> dict[str, Any]:
    """Release the spool copies of packs the worker has **receipted** (CPD-0068): after an outage the spool holds a verified copy of
    every pack that was spooled while the share was away, and the intake refuses to start on any pending spool record. Nothing else
    releases them on this path, so the worker does, once the share carries the pack again.

    Only the records of packs with a receipt are taken (``outage_spool.drain(names=...)``, which reads only those records, never the
    whole pending directory); a spooled pack without a receipt keeps
    its copy -- it is still waiting for its own promotion. ``drain`` promotes (idempotent against the identical master the worker just
    wrote), re-reads and verifies the master on the share, and only then deletes the spool copy and its record; it stops at the first
    sign that the share is away again and writes no ledger. A release that broke off between promote and deletion is simply repeated.
    At most ``max_objects`` objects per call. Returns ``{"released", "kept_without_receipt", "stopped"}``."""
    out: dict[str, Any] = {"released": 0, "kept_without_receipt": 0, "stopped": None}
    if spool_root is None:
        return out
    try:
        directory = spool_root()
        spooled = _spooled_object_ids(directory)
    except (StorageRefusal, OSError) as error:
        out["stopped"] = f"spool unavailable: {type(error).__name__}"
        return out
    receipted = {identifier for identifier in spooled if _has_receipt(workspace, identifier)}
    out["kept_without_receipt"] = len(spooled) - len(receipted)
    if not receipted:
        return out
    try:
        root = preservation_root()
        index = core_pipeline.content_index(workspace, root)
        results = outage_spool.drain(directory, preservation_root=lambda: root, now=now, limit=max_objects, content_index=index,
                                     names=[(area, identifier) for identifier in sorted(receipted) for area in AREAS])
    except (StorageRefusal, OSError, preservation.PreservationError) as error:
        out["stopped"] = f"target_unavailable: {type(error).__name__}"
        return out
    except (ValueError, KeyError, AttributeError, TypeError) as error:             # a broken record is not the share's absence (review #7); ``drain`` reports named ones itself
        out["stopped"] = f"spool_record_error: {type(error).__name__}: {str(error)[:120]}"
        return out
    for row in results:
        if row.action == outage_spool.DRAIN_PRESERVED:
            out["released"] += 1
        elif row.action == outage_spool.DRAIN_TARGET_UNAVAILABLE:
            out["stopped"] = f"target_unavailable: {row.detail}"
        else:
            out["stopped"] = out["stopped"] or f"refused {row.object_id}: {row.detail}"
            out.setdefault("refused", []).append({"object_id": row.object_id, "detail": row.detail})
    return out


def run_step(workspace: core_pipeline.Workspace, preservation_root: Callable[[], Path], **kwargs: Any) -> dict[str, Any]:
    """:func:`_run_step` as the only worker of this workspace: a second worker process is refused at once (an operating-system lock on
    the worker's own directory, never the workspace's writer lock), so the share is never loaded by two of them. Raises
    :class:`exclusive.WorkspaceBusy` for the second."""
    with exclusive(worker_directory(workspace), "preservation worker step"):
        return _run_step(workspace, preservation_root, **kwargs)


def _run_step(workspace: core_pipeline.Workspace, preservation_root: Callable[[], Path], *, now: Callable[[], datetime],
              max_packs: int, max_seconds: float | None = None, pause_seconds: float = 0.0,
              hold: Callable[[], str | None] = lambda: None, sleep: Callable[[float], None] = time.sleep,
              perf: Callable[[], float] = time.monotonic, on_failure: Callable[[str], None] | None = None,
              packs_per_hour: int | None = None, warm_reads_per_hour: int = 0, throttle: Callable[[], int | None] | None = None,
              spool_root: Callable[[], Path] | None = None, spool_policy: outage_spool.SpoolPolicy | None = None,
              spool_max_packs: int = 500) -> dict[str, Any]:
    """One bounded, resumable step: at most ``max_packs`` packs and ``max_seconds``, oldest first, with ``pause_seconds`` between packs.

    ``hold`` is asked before every pack (the share gate, the operator's pause, free space: the caller's composition of the existing
    checks) and ends the step with its reason; while it holds, the queue is spooled (no contact) instead. So does the first pack that
    cannot be preserved (the share went away). ``packs_per_hour`` is the policy's ``catch_up_packs_per_hour`` counted in the worker's
    own status; ``throttle`` (CPD-0051) lowers a step's packs while the share is slow but usable. A pack refused for its content is
    recorded in the status file and skipped until an operator clears it. The step record says what each stage cost per pack."""
    status = read_status(workspace)
    refused: dict[str, str] = dict(status.get("refused") or {})
    began, clock_start = format_instant(now()), perf()
    out: dict[str, Any] = {"at": began, "attempted": 0, "receipted": [], "refused": {}, "stopped_because": None, "queue_before": None,
                           "seconds_by_pack": {}, "warm": None, "spool": None}
    waiting = queue(workspace, skip=refused)
    out["queue_before"] = len(waiting)
    status["heartbeat_at"] = out["at"]
    limit, why_limit = max_packs, "step_budget_spent"
    if packs_per_hour is not None:
        left = _hour_left(status, "catch_up_hour", now(), packs_per_hour)
        if left < limit:
            limit, why_limit = left, "hourly_budget_spent"
    lowered = throttle() if throttle is not None else None
    if lowered is not None and lowered < limit:
        limit, why_limit = lowered, "throttled"
        out["throttled_to"] = lowered
    for identifier in waiting:
        if out["attempted"] >= limit:
            out["stopped_because"] = why_limit
            break
        if max_seconds is not None and perf() - clock_start >= max_seconds:
            out["stopped_because"] = "step_time_spent"
            break
        reason = hold()
        if reason:
            out["stopped_because"] = f"held: {reason}"
            out["spool"] = spool_held(workspace, [p for p in waiting if p not in out["receipted"]], spool_root=spool_root, spool_policy=spool_policy,
                                      now=now(), reason=reason, max_packs=spool_max_packs)
            break
        began_pack = perf()
        try:
            root = preservation_root()
            if warm_reads_per_hour and out["warm"] is None:
                out["warm"] = warm_cache(workspace, root, status, now(), reads_per_hour=warm_reads_per_hour)
            preserve_to_receipt(workspace, identifier, root=root, now=now(), perf=perf)
        except preservation.ContentRefusal as error:
            refused[identifier] = f"{type(error).__name__}: {str(error)[:300]}"
            out["refused"][identifier] = refused[identifier]
            out["attempted"] += 1
            continue
        except StorageRefusal as error:
            out["stopped_because"] = f"target_unavailable: {type(error).__name__}"
            out["spool"] = spool_held(workspace, [p for p in waiting if p not in out["receipted"]], spool_root=spool_root, spool_policy=spool_policy,
                                      now=now(), reason=out["stopped_because"], max_packs=spool_max_packs)
            if isinstance(error, preserved_index.CacheIncomplete):
                status["manifest_cache"] = {**(status.get("manifest_cache") or {}), "missing": None, "checked_hour": None}   # warm it next step
            break
        except (preservation.PreservationError, pack.PackError, OSError) as error:
            cause = error.__cause__ if isinstance(error.__cause__, OSError) else error
            out["stopped_because"] = f"{'io_error' if isinstance(cause, OSError) else 'preservation_error'}: {type(cause).__name__}"
            if on_failure is not None and isinstance(cause, OSError):
                on_failure(f"promotion of {identifier} broke off: {out['stopped_because']}")      # the share gate waits before the next contact
            out["attempted"] += 1
            if packs_per_hour is not None:
                _spend(status, "catch_up_hour", 1)
            break
        out["attempted"] += 1
        if packs_per_hour is not None:
            _spend(status, "catch_up_hour", 1)
        out["receipted"].append(identifier)
        out["seconds_by_pack"][identifier] = round(perf() - began_pack, 3)
        # Persist after every pack: a worker killed mid-step must not forget what it already spent of the hourly budget (a restart
        # would otherwise be allowed the same packs again). One small atomic local write against about 30 s of share I/O per pack.
        status["refused"] = refused
        _write_status(workspace, status)
        if pause_seconds:
            sleep(pause_seconds)
    # CPD-0068: the queue work is done (or the queue was empty) and nothing stopped the step -- now the spool copies of the packs that
    # have a receipt are released, a bounded number of objects (two per pack) per step. Not after any other end of the step: a step that
    # ran out of its budget, its time or the share's patience has asked enough of the share for now.
    out["spool_released"], out["spool_release_stopped"] = 0, None
    if spool_root is not None and out["stopped_because"] is None:
        reason = hold()
        if reason:
            out["spool_release_stopped"] = f"held: {reason}"
        elif max_seconds is not None and perf() - clock_start >= max_seconds:
            out["spool_release_stopped"] = "step_time_spent"
        else:
            released = spool_release(workspace, preservation_root, spool_root=spool_root, now=now(), max_objects=2 * max_packs)
            out["spool_released"], out["spool_release_stopped"] = released["released"], released["stopped"]
            out["spool_kept_without_receipt"] = released["kept_without_receipt"]
    out["seconds"] = round(perf() - clock_start, 3)
    status["refused"] = refused
    status["last_step"] = out
    status["history"] = (list(status.get("history") or []) + [{**{k: out[k] for k in ("at", "attempted", "stopped_because", "seconds")}, "receipted": len(out["receipted"]),
                                                               "spool_released": out["spool_released"]}])[-HISTORY:]
    _write_status(workspace, status)
    return out


def run_loop(workspace: core_pipeline.Workspace, preservation_root: Callable[[], Path], *, now: Callable[[], datetime],
             interval_seconds: float = 30.0, idle_exit_seconds: float | None = None, max_seconds: float | None = None,
             step_max_seconds: float | None = None, sleep: Callable[[float], None] = time.sleep,
             perf: Callable[[], float] = time.monotonic, **step: Any) -> dict[str, Any]:
    """The worker process: hold the lifetime lock, run bounded steps, wait ``interval_seconds`` between them. It ends when the STOP file
    appears in its directory, after ``idle_exit_seconds`` without a pack to do (``None``: it waits for work), or after ``max_seconds``.
    A second worker process is refused at once (:class:`exclusive.WorkspaceBusy`). Returns a record of the loop."""
    started, idle_since, steps, receipted = perf(), None, 0, 0
    ended = "stop_requested"
    step.setdefault("max_packs", 50)
    with exclusive(worker_directory(workspace), "preservation worker"):
        while True:
            if stop_requested(workspace):
                break
            if max_seconds is not None and perf() - started >= max_seconds:
                ended = "time_spent"
                break
            result = _run_step(workspace, preservation_root, now=now, sleep=sleep, perf=perf, max_seconds=step_max_seconds, **step)
            steps += 1
            receipted += len(result["receipted"])
            if result["queue_before"] == 0 and not result.get("spool_released"):       # releasing spool copies is work too
                idle_since = perf() if idle_since is None else idle_since
                if idle_exit_seconds is not None and perf() - idle_since >= idle_exit_seconds:
                    ended = "idle"
                    break
            else:
                idle_since = None
            sleep(interval_seconds)
    return {"ended": ended, "steps": steps, "receipted": receipted, "seconds": round(perf() - started, 3)}


# --- the controller: apply receipts to the ledger ------------------------------------------------------------------------


def _receipt_problem(workspace: core_pipeline.Workspace, receipt: Mapping[str, Any], root: Path | None) -> str | None:
    """Why a receipt does not describe what is in the workspace and on record now, or ``None``. Local reads only, unless ``root`` is
    given: then the two manifests on the share are read (small files) and compared too. With a ``target_id`` the manifest copies the
    worker bound in the workspace's cache are compared without any contact."""
    identifier = receipt.get("pack_id")
    if receipt.get("schema") != RECEIPT_SCHEMA or not isinstance(identifier, str):
        return "not a receipt of this schema"
    try:
        manifest = pack.verify_sealed(workspace.packs, identifier)
    except (pack.PackError, OSError) as error:
        return f"the sealed pack in the workspace does not verify: {type(error).__name__}"
    if (manifest["pack_sha256"], manifest["index_sha256"]) != (receipt.get("pack_sha256"), receipt.get("index_sha256")):
        return "the sealed pack is not the one the receipt names"
    target = receipt.get("target_id")
    local = preserved_index.ManifestCache(Path(workspace.root) / preserved_index.CACHE_DIRECTORY / target, target) if isinstance(target, str) and target else None
    shared = core_pipeline.content_index(workspace, root) if root is not None else None
    for area in AREAS:
        said = (receipt.get("masters") or {}).get(area) or {}
        if said.get("sha256") != (manifest["pack_sha256"] if area == core_pipeline.AREA_PACKS else manifest["index_sha256"]):
            return f"the {area} master in the receipt is not the sealed object"
        if local is not None:
            copy = local._read_copy(local._path(area, identifier), area, identifier)           # a local read, no contact
            if copy is not None and (copy["sha256"] != said["sha256"] or copy["relative_path"] != said["relative_path"]):
                return f"the cached {area} manifest is not the one the receipt names"
        if root is not None:
            held = shared.get(root, area, identifier) if shared is not None else preservation.read_manifest(root, area, identifier)
            if held is None or held["sha256"] != said["sha256"] or held["relative_path"] != said["relative_path"]:
                return f"the {area} manifest on the root is not the one the receipt names"
    return None


@writes_workspace("apply preservation receipts")
def apply_receipts(workspace: core_pipeline.Workspace, *, now: datetime, root: Path | None = None, limit: int | None = None,
                   stop: Callable[[], bool] | None = None, ledger: Any = None) -> dict[str, Any]:
    """The ledger's one writer applies the worker's receipts: ``RAW_PRESERVED`` for every pack whose receipt matches (see
    :func:`_receipt_problem`), oldest first, at most ``limit``, and not after ``stop()`` says so (a time budget of the caller). Makes
    no contact with the share unless ``root`` is given for a manifest cross-check. Returns ``{"preserved": {pack_id: <the shape
    canary_driver._preserve returns>}, "rejected": {pack_id: why}}``; pass ``preserved`` to ``canary_driver._derive``. A receipt whose
    pack is already preserved (inline, by a fallback) is moved to ``applied/`` and not returned again; a receipt that does not match,
    to ``rejected/``: never deleted, and its pack is back in :func:`queue`.

    ``ledger``: the writer's own, current (``core_pipeline.LedgerCache``): the controller applies many receipts a pass and read the whole
    ledger for each pass's chunks; left out, a fresh replay, as always."""
    out: dict[str, Any] = {"preserved": {}, "rejected": {}, "already": [], "busy": []}
    directory = worker_directory(workspace) / RECEIPTS
    ledger = ledger if ledger is not None else workspace.ledger()
    for name in _names(directory):
        if (limit is not None and len(out["preserved"]) >= limit) or (stop is not None and stop()):
            break
        path = directory / f"{name}.json"
        receipt, trouble = _read_settled(path)
        if trouble == "busy":
            out.setdefault("busy", []).append(name)                          # somebody has it open just now: not a verdict, tried again at the next pass
            continue
        if receipt is None:
            out["rejected"][name] = "the receipt is not a JSON object"
            _move(workspace, path, REJECTED)
            continue
        problem = _receipt_problem(workspace, receipt, root)
        if problem is not None:
            out["rejected"][name] = problem
            _move(workspace, path, REJECTED)
            continue
        identifier = receipt["pack_id"]
        entries = [e for e in pack.read_index(workspace.packs, identifier) if e.body_sha256 is not None]
        master = receipt["masters"][core_pipeline.AREA_PACKS]["relative_path"]
        pending = [e for e in entries if ledger.state(e.fetch_id) == "PRESERVATION_PENDING"]
        for entry in pending:
            ledger.transition(entry.fetch_id, "RAW_PRESERVED", at=now,
                              details={"pack_id": identifier, "master": master, "applied_from_receipt": sha256_file(path)[0],
                                       "verified_by": receipt.get("verified_by")})
        if all(ledger.state(e.fetch_id) == "RAW_PRESERVED" for e in entries):
            if pending or not entries:
                out["preserved"][identifier] = {"state": preservation.STATE_PRESERVED, "route": "worker", "pending_location": None, "reason": None}
            else:
                out["already"].append(identifier)                            # preserved by another path meanwhile: nothing to derive again
            _move(workspace, path, APPLIED)
            entry = inbox_path(workspace, identifier)                        # the pack is done: out of the worker's queue (the inbox is the controller's to settle)
            if entry.exists():
                _move(workspace, entry, APPLIED, suffix=".inbox")
        else:                                                                # some fetch is in another state: not this step's to decide
            out["rejected"][identifier] = "a fetch of the pack is neither pending nor preserved"
            _move(workspace, path, REJECTED)
    return out


__all__ = ["RECEIPT_SCHEMA", "HANDOVER_SCHEMA", "WORKER_VERSION", "HandoverConflict", "WorkspaceBusy", "worker_directory", "receipt_path", "inbox_path",
           "worker_alive", "stop_requested", "read_status", "summary", "handover", "seal_for_worker", "reconcile", "queue", "preserve_to_receipt",
           "warm_cache", "spool_held", "spool_release", "run_step", "run_loop", "apply_receipts"]
