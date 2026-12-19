"""The first core section of the pipeline, wired together (decision CPD-0005):

```text
recorded exchanges → acquisition run + fetch records → open pack → sealed pack
    → promotion to the preservation root → document identity → extraction → document version
```

Every step is separately ledgered or content-addressed and can be repeated: a step that already
happened is recognised and skipped, never redone differently. Nothing here touches the network.
Acquisition is the *replay of recorded exchanges*; a live fetcher does not exist.

Stage order and gates enforced in code:

* only a **registered** outlet is acquired for (``Registry.resolve``);
* a fetch is ``FETCHED`` only after its bytes are in the pack and on disk;
* identity and extraction read **only** fetches whose ledger state is ``RAW_PRESERVED``, and read
  them from the preservation root -- or (CPD-0033), right after the caller preserved and re-read the pack on the root in
  the same step, from the workspace copy **only when its bytes hash to the digests the root's manifests record**; never
  an unverified workspace copy.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Iterable, Mapping, Sequence

from . import (__version__, acquisition, extraction, layer_store, outage_spool, pack, preservation, preservation_target, preserved_index,
               resource_policy, storage_contract)
from .acquisition import AcquisitionRun, RecordedExchange
from .canonical import sha256_bytes
from .document_identity import IdentityTables
from .exclusive import writes_workspace
from .identity import OffOriginError
from .ledger import PRESERVATION, Ledger, LedgerError, LedgerTornTail
from .registry import Registry
from .storage_roots import StorageRefusal

AREA_PACKS = "raw"
AREA_INDEXES = "raw_index"

COMPONENT_VERSIONS = {
    "fetch_record": acquisition.FETCH_RECORD_SCHEMA,
    "pack_writer": pack.PACK_WRITER_VERSION,
    "preservation_policy": preservation.POLICY_VERSION,
}


class NotPreserved(RuntimeError):
    """A derived stage was asked to read a fetch that is not ``RAW_PRESERVED``."""


@dataclass(frozen=True)
class Workspace:
    """The layout of the runtime workspace. The root itself is resolved by the caller."""

    root: Path

    @property
    def packs(self) -> Path:
        return self.root / "packs"

    @property
    def ledger_path(self) -> Path:
        return self.root / "ledgers" / "preservation.jsonl"

    @property
    def identity(self) -> Path:
        return self.root / "identity"

    @property
    def layers(self) -> Path:
        return self.root / "layers"

    def ledger(self) -> Ledger:
        return Ledger(self.ledger_path, PRESERVATION, track_state="PRESERVATION_PENDING")

    def layer_store(self) -> layer_store.LayerStore:
        self.layers.mkdir(parents=True, exist_ok=True)
        return layer_store.LayerStore(self.layers)


class LedgerViewChanged(LedgerError):
    """The periodic replay of the whole ledger does not give what the writer's view holds: an earlier record was changed."""


class LedgerCache:
    """The writer's one ledger, read in full once and then extended by what is appended (``Ledger.refresh``), for a process that is
    its workspace's only writer (CPD-0037: the intake controller). ``Workspace.ledger()`` replays all of the file at every call
    (412,000 records, 1.5 to 3 s, on 2026-12-19); per pack the controller did that five times over, and the backlog of
    ``in8-20261219-72h`` grew because of it. A reader that opens a fresh ledger gets exactly what it got before.

    Nothing of the ledger's guarantees is given up: ``refresh`` checks every appended record against the one before it and against
    the machine, a file that is shorter than it was read or does not continue the chain is refused, and **the whole file is
    replayed again from scratch every ``verify_every_seconds``** and compared with this view (length, chain head): a record changed
    behind the writer's back is found by that replay's own chain check or by the comparison, within that time and always at the
    finalization (which opens a fresh ledger). One object is handed out, so that a transition made through it and a record
    another ledger object of this process appended are both seen at the next ``get``."""

    def __init__(self, workspace: "Workspace", *, verify_every_seconds: float = 600.0, monotonic: Callable[[], float] | None = None) -> None:
        import time

        self.workspace, self.verify_every_seconds = workspace, verify_every_seconds
        self._monotonic = monotonic or time.monotonic
        self._ledger: Ledger | None = None
        self._verified_at = 0.0
        self.replays, self.refreshes, self.resyncs = 0, 0, 0     # what it cost, for the measurement of the controller

    def get(self) -> Ledger:
        now = self._monotonic()
        if self._ledger is not None:
            try:
                self._ledger.refresh()
                self.refreshes += 1
                if now - self._verified_at < self.verify_every_seconds:
                    return self._ledger
                fresh = self.workspace.ledger()                  # the periodic proof: the whole file again, from scratch
                self.replays += 1
                if (len(fresh), fresh._chain, fresh._size) != (len(self._ledger), self._ledger._chain, self._ledger._size):
                    raise LedgerViewChanged(f"{self.workspace.ledger_path.name}: the writer's view ({len(self._ledger)} records) is not what "
                                            f"the file replays to ({len(fresh)} records): the ledger changed behind the writer")
                self._verified_at = now
                return self._ledger
            except (LedgerTornTail, LedgerViewChanged):
                raise                                            # a half-written line is for ``recovery`` to repair, never to read past
            except LedgerError:
                self.resyncs += 1                                # the file was cut back (a repair) or replaced: what a fresh replay accepts stands
        self._ledger, self._verified_at, self.replays = self.workspace.ledger(), now, self.replays + 1
        return self._ledger

    def forget(self) -> None:
        """The next ``get`` replays the file again (after anything that moved or replaced the workspace's files)."""
        self._ledger = None


def recorded_replay_run(started_at: datetime, outlet_ids: Sequence[str], configuration: Mapping[str, Any]) -> AcquisitionRun:
    """The run identity of a replay of recorded exchanges under the current software."""
    return AcquisitionRun(
        kind=acquisition.RUN_KIND_RECORDED_REPLAY,
        started_at=started_at,
        outlet_ids=tuple(sorted(set(outlet_ids))),
        discovery_method="recorded_exchanges",
        software_version=__version__,
        component_versions=COMPONENT_VERSIONS,
        configuration=configuration,
    )


# --- acquisition ----------------------------------------------------------------------------------


@writes_workspace("acquire recorded exchanges")
def acquire_recorded(
    workspace: Workspace,
    registry: Registry,
    run: AcquisitionRun,
    outlet_id: str,
    exchanges: Iterable[RecordedExchange],
) -> dict[str, Any]:
    """Turn recorded exchanges into fetch records in open packs. Resumable: calling it again with
    the same run and exchanges completes what an interrupted call left undone and repeats nothing.
    """
    registry.resolve(outlet_id)
    acquisition.open_run(workspace.root, run)
    ledger = workspace.ledger()
    packs: dict[str, pack.OpenPack] = {}
    counts = {"fetched": 0, "fetch_failed": 0, "already_recorded": 0}
    for exchange in exchanges:
        _, status = record_exchange(workspace, ledger, packs, run, outlet_id, exchange)
        counts[status] += 1
    return {"run_id": run.run_id, "open_pack_ids": sorted(packs), "counts": counts}


def record_exchange(
    workspace: Workspace,
    ledger: Ledger,
    packs: dict[str, pack.OpenPack],
    run: AcquisitionRun,
    outlet_id: str,
    exchange: RecordedExchange,
) -> tuple[dict[str, Any], str]:
    """Put one exchange on record: fetch record, ledger, open pack — in that order of commitment.

    The ledger says ``FETCH_PLANNED`` before the bytes are written and ``FETCHED`` only after they
    are on disk. An exchange that is already recorded is recognised and not written twice.
    Returns the fetch record and ``fetched`` / ``fetch_failed`` / ``already_recorded``.
    """
    record = acquisition.build_fetch_record(run, outlet_id, exchange)
    fetch_id = record["fetch_id"]
    # The pack of this outlet and day that this call already writes to; else the first of that day that is not sealed.
    day = pack.utc_day_of(record["fetch_started_at"])
    stem = pack.pack_id(outlet_id, day)[:-3]
    identifier = next((known for known in sorted(packs) if known.startswith(stem)), None) or pack.first_unsealed_id(workspace.packs, outlet_id, day)
    target = record["outcome"]
    state = ledger.state(fetch_id)
    if state not in (None, "DISCOVERED", "FETCH_PLANNED"):
        return record, "already_recorded"
    if identifier not in packs:
        packs[identifier] = pack.OpenPack(workspace.packs, identifier, opened_at=run.started_at)
    if state is None:
        ledger.transition(fetch_id, "DISCOVERED", at=exchange.fetch_started_at,
                          details={"run_id": run.run_id, "channel_id": record["discovery"]["channel_id"]})
    if state in (None, "DISCOVERED"):
        ledger.transition(fetch_id, "FETCH_PLANNED", at=exchange.fetch_started_at, details={"run_id": run.run_id})
    if fetch_id not in packs[identifier]:
        packs[identifier].append(record, exchange.body)
    ledger.transition(fetch_id, target, at=exchange.fetch_finished_at,
                      details={"pack_id": identifier, "failure_reason": record["failure_reason"]})
    return record, "fetched" if target == acquisition.OUTCOME_FETCHED else "fetch_failed"


# --- preservation ---------------------------------------------------------------------------------


def reconcile_ledger_with_pack(ledger: Ledger, identifier: str, entries: Sequence[pack.PackEntry], *, at: datetime) -> list[str]:
    """Complete the ledger from the evidence of a verified pack.

    A fetch is written to the pack *before* its ``FETCHED`` / ``FETCH_FAILED`` transition. A
    process that dies in between leaves the fetch in the pack — whole, verified by the scan that
    produced ``entries`` — and the ledger at ``FETCH_PLANNED``. The pack is the evidence that the
    fetch ended and how; the missing transition is recorded here, marked as reconciled. Nothing
    else is ever reconciled: a state the pack does not prove is not written.
    """
    reconciled = []
    for entry in entries:
        if ledger.state(entry.fetch_id) == "FETCH_PLANNED":
            ledger.transition(entry.fetch_id, entry.outcome, at=at,
                              details={"pack_id": identifier, "reconciled_from_pack": True})
            reconciled.append(entry.fetch_id)
    return reconciled


def pack_relative_path(identifier: str, suffix: str) -> str:
    outlet = pack.pack_outlet(identifier)
    return f"{outlet[:2]}/{outlet}/{identifier}{suffix}"


def _pack_objects(workspace: Workspace, identifier: str, manifest: Mapping[str, Any]) -> list[dict[str, Any]]:
    """The two objects a sealed pack is preserved as: the pack and its index (same id, two areas)."""
    return [
        {"source": workspace.packs / f"{identifier}.warc.gz", "area": AREA_PACKS, "object_id": identifier,
         "relative_path": pack_relative_path(identifier, ".warc.gz"), "declared_sha256": manifest["pack_sha256"],
         "details": {"pack": manifest}},
        {"source": workspace.packs / f"{identifier}.index.jsonl", "area": AREA_INDEXES, "object_id": identifier,
         "relative_path": pack_relative_path(identifier, ".index.jsonl"), "declared_sha256": manifest["index_sha256"],
         "details": {"pack_id": identifier}},
    ]


def _seal_and_mark_pending(workspace: Workspace, identifier: str, now: datetime, *, ledger: Ledger | None = None):
    """Seal the pack and bring its fetches to ``PRESERVATION_PENDING``. Needs no preservation root:
    whatever happens to the target afterwards, the pack is sealed, verified and honestly pending.

    ``ledger``: the writer's own, current (``LedgerCache``): the controller sealed some 60 packs at the end of a cycle and read the
    whole ledger for each of them; left out, a fresh replay, as always.
    """
    manifest = pack.seal(workspace.packs, identifier, sealed_at=now)
    ledger = ledger if ledger is not None else workspace.ledger()
    index = pack.read_index(workspace.packs, identifier)
    reconcile_ledger_with_pack(ledger, identifier, index, at=now)
    entries = [entry for entry in index if entry.body_sha256 is not None]
    for entry in entries:
        if ledger.state(entry.fetch_id) == "FETCHED":
            ledger.transition(entry.fetch_id, "RAW_VERIFIED", at=now,
                              details={"pack_id": identifier, "pack_sha256": manifest["pack_sha256"]})
    for entry in entries:
        if ledger.state(entry.fetch_id) == "RAW_VERIFIED":
            ledger.transition(entry.fetch_id, "PRESERVATION_PENDING", at=now, details={"pack_id": identifier})
    return manifest, ledger, [entry.fetch_id for entry in entries]


def _confirm_preserved(ledger: Ledger, identifier: str, fetch_ids: Iterable[str], preservation_root: Path, now: datetime) -> str:
    """``RAW_PRESERVED`` is a claim about bytes on the preservation root: both masters are re-read and
    hashed before any fetch is given that state. Returns the master's relative path.
    """
    for area in (AREA_PACKS, AREA_INDEXES):
        if not preservation.verify_master(preservation_root, area, identifier):
            raise preservation.PreservationError(f"{identifier}: promoted {area} master does not verify")
    master = preservation.read_manifest(preservation_root, AREA_PACKS, identifier)["relative_path"]
    for fetch_id in fetch_ids:
        if ledger.state(fetch_id) == "PRESERVATION_PENDING":
            ledger.transition(fetch_id, "RAW_PRESERVED", at=now, details={"pack_id": identifier, "master": master})
    return master


@dataclass(frozen=True)
class PackPreservation:
    """What one preservation step of a pack ended in. ``state`` is this repository's ledger state
    (``RAW_PRESERVED`` or ``PRESERVATION_PENDING``); ``pending_location`` is the joint storage
    contract's answer to "where is the complete local copy" (``SPOOL``, ``WORKSPACE`` or ``None``).
    """

    pack_id: str
    state: str
    route: str                      # direct | spooled | workspace
    pending_location: str | None = None
    promotion: preservation.PromotionResult | None = None
    reason: str | None = None


ROUTE_DIRECT, ROUTE_SPOOLED, ROUTE_WORKSPACE = "direct", "spooled", "workspace"


@writes_workspace("preserve a pack, or keep it pending through an outage")
def preserve_pack(
    workspace: Workspace,
    identifier: str,
    *,
    preservation_root: Callable[[], Path],
    now: datetime,
    spool_root: Callable[[], Path] | None = None,
    spool_policy: outage_spool.SpoolPolicy | None = None,
) -> PackPreservation:
    """The preservation step of the acquisition path, with the outage path wired in
    (``crosscorpus-storage/v1`` §7, CPD-0015).

    The pack is sealed and its fetches are ``PRESERVATION_PENDING`` before the target is asked for.
    ``preservation_root`` resolves the root **at this moment** and raises a ``StorageRefusal`` when
    the target cannot be used.

    * target available: promotion, re-read of both masters, then ``RAW_PRESERVED`` — ``direct``;
    * target unavailable (a refusal of the root, or an I/O failure during promotion): nothing is
      ``RAW_PRESERVED``. With a usable spool, verified copies of the pack and its index are spooled
      within the spool's bounds — ``spooled``. Without a spool, or when the spool root cannot be
      used or is full, the sealed pack stays in the workspace — ``workspace``. In both cases the
      fetches stay ``PRESERVATION_PENDING`` and :func:`drain_spooled_packs` or a later call completes
      the step. **Nothing is deleted on any of these paths.**
    * a refusal about content (hash mismatch, identity conflict) is raised, never spooled.

    Repeatable at every point.
    """
    manifest, ledger, fetch_ids = _seal_and_mark_pending(workspace, identifier, now)
    objects = _pack_objects(workspace, identifier, manifest)
    try:
        root = preservation_root()
        index = content_index(workspace, root)
        result = None
        for item in objects:
            promoted = preservation.promote(item["source"], root=root, area=item["area"], object_id=item["object_id"],
                                            relative_path=item["relative_path"], declared_sha256=item["declared_sha256"],
                                            details=item["details"], now=now, content_index=index)
            result = result or promoted
        _confirm_preserved(ledger, identifier, fetch_ids, root, now)
        return PackPreservation(identifier, preservation.STATE_PRESERVED, ROUTE_DIRECT, promotion=result)
    except preservation.ContentRefusal:
        raise
    except preservation.PreservationError as error:
        if not isinstance(error.__cause__, OSError):
            raise
        reason, primary = f"io_error: {type(error.__cause__).__name__}", storage_contract.STATE_UNREACHABLE
        resource_policy.report_failure(preservation_root, f"promotion of {identifier} broke off: {reason}")   # the share gate waits before the next contact
    except StorageRefusal as error:
        reason, primary = f"target_unavailable: {type(error).__name__}", storage_contract.STATE_UNREACHABLE

    spool_state, spooled = storage_contract.STATE_NOT_CONFIGURED, False
    if spool_root is not None and spool_policy is not None:
        try:
            directory = spool_root()
            spool_state = storage_contract.STATE_AVAILABLE
            for item in objects:
                outage_spool.spool_object(item["source"], spool_root=directory, policy=spool_policy, reason=reason, area=item["area"],
                                          object_id=item["object_id"], relative_path=item["relative_path"],
                                          declared_sha256=item["declared_sha256"], details=item["details"], now=now)
            spooled = True
        except preservation.ContentRefusal:
            raise
        except outage_spool.SpoolCapacityExceeded as refusal:
            reason += f"; spool full: {refusal}"
        except (StorageRefusal, OSError) as refusal:
            # A configured spool that cannot be used deletes nothing and marks nothing as done:
            # the sealed pack stays in the workspace, pending.
            spool_state = storage_contract.STATE_UNREACHABLE
            reason += f"; spool unavailable: {type(refusal).__name__}"
    outcome = storage_contract.preservation_outcome(
        content_ok=True, primary=primary, primary_copy_verified=False, record_written=False, spool=spool_state,
        spool_has_capacity=spooled, spool_copy_verified=spooled)
    assert outcome["state"] == storage_contract.OBJECT_PENDING and outcome["local_copy_protected"]
    return PackPreservation(identifier, preservation.STATE_PENDING,
                            ROUTE_SPOOLED if outcome["pending_location"] == storage_contract.PENDING_IN_SPOOL else ROUTE_WORKSPACE,
                            pending_location=outcome["pending_location"], reason=reason)


@writes_workspace("spool a pending pack")
def spool_pending_pack(
    workspace: Workspace, identifier: str, *, spool_root: Path, spool_policy: outage_spool.SpoolPolicy, reason: str, now: datetime
) -> dict[str, Any]:
    """CPD-0051: a verified copy of a sealed, ``PRESERVATION_PENDING`` pack (the pack and its index) in the SPOOL while the
    primary is held -- **without contacting the primary**. The sealed pack is re-verified against its manifest first; the fetches
    stay ``PRESERVATION_PENDING``; nothing is deleted; the workspace copy stays. :func:`drain_spooled_packs` later promotes the
    spooled objects with the same promotion function, verifies them on the primary and only then releases the spool's copy
    (contract P5-P8). Idempotent: an object already spooled with the same digest is left; another digest is an identity conflict."""
    manifest = pack.verify_sealed(workspace.packs, identifier)
    ledger = workspace.ledger()
    index = pack.read_index(workspace.packs, identifier)
    states = {ledger.state(entry.fetch_id) for entry in index if entry.body_sha256 is not None}
    if states == {"RAW_PRESERVED"}:
        return {"pack_id": identifier, "spooled": False, "why": "already RAW_PRESERVED"}
    if "PRESERVATION_PENDING" not in states or states - {"PRESERVATION_PENDING", "RAW_PRESERVED"}:
        raise preservation.PreservationError(f"{identifier}: fetches in states {sorted(map(str, states))}; only a sealed pending pack is spooled")
    for item in _pack_objects(workspace, identifier, manifest):
        outage_spool.spool_object(item["source"], spool_root=spool_root, policy=spool_policy, reason=reason, area=item["area"],
                                  object_id=item["object_id"], relative_path=item["relative_path"],
                                  declared_sha256=item["declared_sha256"], details=item["details"], now=now)
    return {"pack_id": identifier, "spooled": True, "pack_sha256": manifest["pack_sha256"], "index_sha256": manifest["index_sha256"]}


@writes_workspace("drain spooled packs")
def drain_spooled_packs(
    workspace: Workspace, *, spool_root: Path, preservation_root: Callable[[], Path], now: datetime, limit: int | None = None
) -> dict[str, Any]:
    """Replay what the spool holds, then complete the ledger for every pack that is now preserved.

    The spool's own drain promotes each object with the same promotion function, re-reads and
    verifies the master on the target, and only then releases its copy (``outage_spool.drain``).
    A pack whose pack **and** index both verify on the target gets its fetches ``RAW_PRESERVED``;
    a pack of which only one object arrived stays pending. Repeatable; stops when the target is
    still unavailable. ``limit`` (CPD-0051, a throttled step): at most that many spooled objects,
    and only the packs they belong to are confirmed (not every pending pack of the workspace).
    """
    index = None
    if outage_spool.pending_records(spool_root):
        try:
            index = content_index(workspace, preservation_root())     # the target's manifest cache, as preserve_pack uses it
        except StorageRefusal:
            index = None                                           # the drain below meets the same refusal and stops
    drained = outage_spool.drain(spool_root, preservation_root=preservation_root, now=now, limit=limit, content_index=index)
    report: dict[str, Any] = {"drained": [{"object_id": row.object_id, "action": row.action, "detail": row.detail} for row in drained],
                              "packs_preserved": [], "packs_pending": []}
    ledger = workspace.ledger()
    pending = sorted({record.details["pack_id"] for record in ledger.records()
                      if record.new_state == "PRESERVATION_PENDING" and ledger.state(record.subject) == "PRESERVATION_PENDING"})
    if limit is not None:
        touched = {row.object_id for row in drained if row.action == outage_spool.DRAIN_PRESERVED}
        still = {r["object_id"] for r in outage_spool.pending_records(spool_root)}
        pending = [p for p in pending if p in touched and p not in still]      # both objects of the pack are out of the spool
    if not pending:
        return report
    try:
        root = preservation_root()
    except StorageRefusal:
        report["packs_pending"] = pending
        return report
    for identifier in pending:
        try:
            preserved = open_preserved_pack(root, identifier)
        except (NotPreserved, preservation.PreservationError, OSError):
            report["packs_pending"].append(identifier)
            continue
        _confirm_preserved(ledger, identifier, [fetch_id for fetch_id, entry in preserved.entries.items() if entry.body_sha256 is not None], root, now)
        report["packs_preserved"].append(identifier)
    return report


@writes_workspace("seal and preserve a pack")
def seal_and_preserve(
    workspace: Workspace, identifier: str, *, preservation_root: Path, now: datetime
) -> preservation.PromotionResult:
    """Seal a pack, promote it and its index, and only then mark its fetches ``RAW_PRESERVED``.

    The direct path with an already resolved root; :func:`preserve_pack` is the entry that also
    handles an unavailable target. Repeatable at every point: sealing, promotion and each ledger
    transition recognise their own completed state.
    """
    manifest = pack.seal(workspace.packs, identifier, sealed_at=now)
    ledger = workspace.ledger()
    index = pack.read_index(workspace.packs, identifier)
    reconcile_ledger_with_pack(ledger, identifier, index, at=now)
    entries = [entry for entry in index if entry.body_sha256 is not None]
    for entry in entries:
        if ledger.state(entry.fetch_id) == "FETCHED":
            ledger.transition(entry.fetch_id, "RAW_VERIFIED", at=now,
                              details={"pack_id": identifier, "pack_sha256": manifest["pack_sha256"]})
    for entry in entries:
        if ledger.state(entry.fetch_id) == "RAW_VERIFIED":
            ledger.transition(entry.fetch_id, "PRESERVATION_PENDING", at=now, details={"pack_id": identifier})

    index_cache = content_index(workspace, preservation_root)
    result = preservation.promote(
        workspace.packs / f"{identifier}.warc.gz", root=preservation_root, area=AREA_PACKS, object_id=identifier,
        relative_path=pack_relative_path(identifier, ".warc.gz"), declared_sha256=manifest["pack_sha256"],
        details={"pack": manifest}, now=now, content_index=index_cache,
    )
    preservation.promote(
        workspace.packs / f"{identifier}.index.jsonl", root=preservation_root, area=AREA_INDEXES,
        object_id=identifier, relative_path=pack_relative_path(identifier, ".index.jsonl"),
        declared_sha256=manifest["index_sha256"], details={"pack_id": identifier}, now=now, content_index=index_cache,
    )
    # RAW_PRESERVED is a claim about bytes on the preservation root: both masters are re-read
    # and hashed before any fetch is given that state.
    for area in (AREA_PACKS, AREA_INDEXES):
        if not preservation.verify_master(preservation_root, area, identifier):
            raise preservation.PreservationError(f"{identifier}: promoted {area} master does not verify")
    for entry in entries:
        if ledger.state(entry.fetch_id) == "PRESERVATION_PENDING":
            ledger.transition(entry.fetch_id, "RAW_PRESERVED", at=now,
                              details={"pack_id": identifier, "master": result.relative_path})
    return result


def content_index(workspace: Workspace, preservation_root: Path) -> preserved_index.ManifestCache | None:
    """The workspace's manifest cache of the target at ``preservation_root`` (CPD-0033), or ``None`` when it cannot be
    named (no identity marker); then every caller reads the root as before."""
    try:
        return preserved_index.ManifestCache.for_root(workspace.root, Path(preservation_root))
    except (OSError, preservation_target.TargetError):
        return None


READ_FROM_ROOT, READ_FROM_VERIFIED_LOCAL_COPY = "PRESERVATION_ROOT", "VERIFIED_LOCAL_COPY"


@dataclass(frozen=True)
class PreservedPack:
    """A preserved pack, verified before anything is taken from it: either its masters on the preservation root, or the
    workspace's byte-identical copy whose bytes hash to the digests the root's manifests record (``read_from``)."""

    pack_id: str
    path: Path
    manifest: Mapping[str, Any]
    entries: Mapping[str, pack.PackEntry]
    read_from: str = READ_FROM_ROOT

    def fetch_record(self, fetch_id: str) -> dict[str, Any]:
        return pack.read_fetch_record(self.path, self.entries[fetch_id])

    def body(self, fetch_id: str) -> bytes:
        return pack.read_body(self.path, self.entries[fetch_id])


_RESOLVE = object()


def open_preserved_pack(preservation_root: Path, identifier: str, *, workspace: Workspace | None = None,
                        trust_local_copy: bool = False, cache: Any = _RESOLVE) -> PreservedPack:
    """Open a preserved pack: master and index must verify against their manifests, and the index
    must be the one the pack manifest names.

    With ``workspace`` (CPD-0033) the manifests come from the workspace's manifest cache of this target (read from the
    root and copied when not held). By default both masters are then re-hashed on the root and read from there, as
    always: a pack whose master no longer verifies is not read. **Only** with ``trust_local_copy`` -- which a caller
    passes for a pack whose masters it has itself just re-read on the root in the same step (the derivation right after
    ``preserve_pack`` returned ``RAW_PRESERVED``) -- the workspace's sealed pack and index are read instead, and only when
    they hash to the manifests' digests: they are the bytes that verification found on the root seconds before. A
    missing manifest on the root is ``NotPreserved`` in every case.

    ``cache``: the manifest cache of this target, when the caller opens many packs of one locked run and has resolved it once (a
    target's identity marker is read from the root each time the cache is resolved: one small read on the share per pack
    otherwise). ``None`` reads every manifest from the root. Left out: resolved here, as always.
    """
    if cache is _RESOLVE:
        cache = content_index(workspace, preservation_root) if workspace is not None else None
    if cache is not None:
        held, index = cache.get(preservation_root, AREA_PACKS, identifier), cache.get(preservation_root, AREA_INDEXES, identifier)
    else:
        held = preservation.read_manifest(preservation_root, AREA_PACKS, identifier)
        index = preservation.read_manifest(preservation_root, AREA_INDEXES, identifier)
    if held is None or index is None:
        raise NotPreserved(f"{identifier} is not on the preservation root")
    manifest = held["details"]["pack"]
    if index["sha256"] != manifest["index_sha256"] or held["sha256"] != manifest["pack_sha256"]:
        raise preservation.PreservationError(f"{identifier}: preserved index and pack do not belong together")
    local = (preserved_index.verified_local_copy(workspace.packs, identifier, held, index)
             if trust_local_copy and workspace is not None else None)
    if local is not None:
        pack_path, index_path, read_from = local[0], local[1], READ_FROM_VERIFIED_LOCAL_COPY
    else:
        for area in (AREA_PACKS, AREA_INDEXES):
            if not preservation.verify_master(preservation_root, area, identifier):
                raise preservation.PreservationError(f"{identifier}: preserved {area} master does not verify")
        pack_path, index_path, read_from = preservation_root / held["relative_path"], preservation_root / index["relative_path"], READ_FROM_ROOT
    entries = {}
    for line in index_path.read_bytes().split(b"\n")[:-1]:
        row = json.loads(line.decode("utf-8"))
        row.pop("schema"), row.pop("pack_id")
        entries[row["fetch_id"]] = pack.PackEntry(**row)
    return PreservedPack(identifier, pack_path, manifest, entries, read_from)


# --- identity and extraction ----------------------------------------------------------------------


@writes_workspace("identity and extraction")
def identify_and_extract(
    workspace: Workspace,
    registry: Registry,
    *,
    preservation_root: Path,
    identifier: str,
    extractor: extraction.Extractor = extraction.BASELINE,
    now: datetime | None = None,
    identity_directory: Path | None = None,
    read_only_layers: bool = False,
    skip_unpreserved: bool = False,
    trust_local_copy: bool = False,
    ledger: Ledger | None = None,
    tables: IdentityTables | None = None,
    manifest_cache: Any = _RESOLVE,
) -> list[dict[str, Any]]:
    """Assign documents and versions for every fetched entry of a preserved pack.

    ``ledger`` / ``tables``: the writer's own, already read, for a caller that derives many packs in one go (the intake controller:
    one replay of the ledger and one read of the identity tables per pass, not per pack). Left out: read here, as always.

    Reads preserved bodies only (``open_preserved_pack``: the masters on the preservation root, re-hashed there; or, with
    ``trust_local_copy`` for a pack the caller has just preserved and verified on the root in the same step, CPD-0033,
    the workspace's copy whose bytes hash to the root manifests' digests), and only for fetches the ledger records as
    ``RAW_PRESERVED``. Idempotent: a second call finds every extraction in the layer store and
    every assignment in the identity tables.

    ``identity_directory`` / ``read_only_layers``: the rebuild of the identity tables from preserved
    evidence (CPD-0010) writes them to another, new directory and **writes no layer**: a stored
    extraction that verifies is used, any other is derived in memory and not stored.
    ``skip_unpreserved``: a fetch the ledger does not (yet) record as ``RAW_PRESERVED`` is left out
    instead of refused — the rebuild covers what is preserved and says nothing about the rest.
    """
    preserved = open_preserved_pack(preservation_root, identifier, workspace=workspace, trust_local_copy=trust_local_copy, cache=manifest_cache)
    ledger = ledger if ledger is not None else workspace.ledger()
    tables = tables if tables is not None else IdentityTables(identity_directory or workspace.identity)
    store = (workspace.layer_store() if workspace.layers.is_dir() else None) if read_only_layers else workspace.layer_store()
    rules = registry.url_rules(pack.pack_outlet(identifier))
    results = []
    for fetch_id, entry in preserved.entries.items():
        if entry.body_sha256 is None:
            continue
        if ledger.state(fetch_id) != "RAW_PRESERVED":
            if skip_unpreserved:
                continue
            raise NotPreserved(f"{fetch_id} is {ledger.state(fetch_id)}, not RAW_PRESERVED")
        record = preserved.fetch_record(fetch_id)
        if record["fetch_kind"] != acquisition.FETCH_KIND_ITEM:
            continue  # a channel document or a robots file is evidence, never a document
        body = preserved.body(fetch_id)
        result: dict[str, Any] = {"fetch_id": fetch_id, "body_sha256": entry.body_sha256, "pack_id": identifier}
        if record.get("revalidates", "not_applicable") != "not_applicable":
            # A 304: the server confirmed an earlier body. No body here, so no key of its own and
            # no extraction: one more observation of the revalidated fetch's document and version.
            # A 304 is the server's statement about a body. It is believed only for a body this
            # corpus actually holds: the revalidated fetch must be preserved, with that very hash.
            target = record["revalidates"]
            if ledger.state(target["fetch_id"]) != "RAW_PRESERVED" or not _holds_body(ledger, preservation_root, target, workspace):
                results.append({**result, "identity": "revalidation_target_not_preserved", "document_id": None,
                                "document_version_id": None})
                continue
            assigned = tables.assign_revalidation(record)
            if assigned is None:
                results.append({**result, "identity": "revalidation_target_unknown", "document_id": None,
                                "document_version_id": None})
            else:
                results.append({**result, "identity": "assigned", "document_id": assigned[0], "is_new_document": False,
                                "url_key": tables.observations[fetch_id]["url_key"], "url_key_basis": "revalidation",
                                "extraction_outcome": "NOT_APPLICABLE", "extraction_fingerprint": None,
                                "extraction_artifact_id": None, "extraction_status": "NOT_APPLICABLE",
                                "document_version_id": assigned[1][-1] if assigned[1] else None,
                                "is_new_version": False, "duplicate_of": None})
            continue
        try:
            assignment = tables.assign_document(rules, record, body)
        except OffOriginError:
            results.append({**result, "identity": "off_origin", "document_id": None, "document_version_id": None})
            continue
        extracted, fingerprint, stored = _extract_stored(store, extractor, record, body, now, read_only=read_only_layers)
        result.update(
            identity="assigned", document_id=assignment.document_id, is_new_document=assignment.is_new_document,
            url_key=assignment.url_key, url_key_basis=assignment.url_key_basis,
            extraction_outcome=extracted.outcome, extraction_fingerprint=fingerprint,
            extraction_artifact_id=stored.artifact_id, extraction_status=stored.status,
            document_version_id=None, is_new_version=False, duplicate_of=None,
        )
        if extracted.outcome == extraction.OUTCOME_EXTRACTED:
            version = tables.assign_version(
                assignment.document_id, fetch_id,
                extracted_text_sha256=extracted.extracted_text_sha256, body_text_sha256=extracted.body_text_sha256,
                extractor=extractor.name, extractor_version=extractor.version, extraction_fingerprint=fingerprint,
                has_body_text=bool(extracted.body_text),
            )
            result.update(document_version_id=version.document_version_id, is_new_version=version.is_new_version,
                          duplicate_of=version.duplicate_of)
        results.append(result)
    return results


def _holds_body(ledger: Ledger, preservation_root: Path, target: Mapping[str, Any], workspace: Workspace | None = None) -> bool:
    """Whether the preservation root holds the fetch a 304 names, with the body hash it names."""
    held = next((record.details.get("pack_id") for record in ledger.records()
                 if record.subject == target["fetch_id"] and record.new_state == "RAW_PRESERVED"), None)
    if held is None:
        return False
    try:
        entry = open_preserved_pack(preservation_root, held, workspace=workspace).entries.get(target["fetch_id"])
    except (NotPreserved, preservation.PreservationError, pack.PackError):
        return False
    return entry is not None and entry.body_sha256 == target["body_sha256"]


def _extraction_arguments(record: Mapping[str, Any]) -> dict[str, str]:
    return {
        "content_type": record["response"]["content_type"],
        "declared_charset": extraction.declared_charset_of(record["response"]["headers"]),
        "content_encoding": record["response"]["content_encoding"],
    }


def extraction_fingerprint(extractor: extraction.Extractor, record: Mapping[str, Any]) -> str:
    inputs, parameters = extraction.fingerprint_inputs(record["body_sha256"], **_extraction_arguments(record))
    return layer_store.fingerprint(extraction.STAGE, extractor.stage_version, inputs, parameters)


class _Derived:
    """An extraction derived in memory and stored nowhere (the read-only rebuild)."""

    status = "DERIVED_NOT_STORED"

    def __init__(self, artifact_id: str) -> None:
        self.artifact_id = artifact_id


def _extract_stored(store, extractor, record, body, now, *, read_only=False):
    fingerprint = extraction_fingerprint(extractor, record)
    if read_only:
        # A layer is derived state. The rebuild uses a stored answer that verifies; a missing or
        # unverifiable one is derived again from the preserved bytes — and stored nowhere.
        try:
            held = store.get(extraction.STAGE, fingerprint) if store is not None else None
            if held is not None:
                store.read(extraction.STAGE, fingerprint)
        except layer_store.LayerStoreError:
            held = None
        if held is None:
            extracted = extractor.run(body, body_sha256=record["body_sha256"], **_extraction_arguments(record))
            return extracted, fingerprint, _Derived(layer_store.artifact_id(fingerprint, sha256_bytes(extracted.payload)))
    else:
        held = store.get(extraction.STAGE, fingerprint)
    if held is not None:
        stored_record = json.loads(store.read(extraction.STAGE, fingerprint).decode("utf-8"))
        # The fingerprint names the extractor version, not the record's schema. A stored answer
        # is used only as what it says it is: this schema, this extractor, this body.
        if (stored_record.get("schema"), stored_record.get("extractor"), (stored_record.get("input") or {}).get("body_sha256")) != (
                extractor.schema, {"name": extractor.name, "version": extractor.version}, record["body_sha256"]):
            raise layer_store.LayerStoreError(
                f"extraction {fingerprint[:16]}…: the stored record is not a {extractor.schema} record "
                f"of {extractor.stage_version} for this body; it is not reinterpreted")
        return extraction.Extraction(stored_record), fingerprint, held
    extracted = extractor.run(body, body_sha256=record["body_sha256"], **_extraction_arguments(record))
    stored = store.put(
        extraction.STAGE, fingerprint, extracted.payload,
        provenance={"fetch_id": record["fetch_id"], "run_id": record["run_id"], "software_version": __version__},
        now=now,
    )
    return extracted, fingerprint, stored


@writes_workspace("replay an extraction")
def replay_extraction(
    workspace: Workspace,
    *,
    preservation_root: Path,
    identifier: str,
    fetch_id: str,
    extractor: extraction.Extractor = extraction.BASELINE,
    now: datetime | None = None,
) -> dict[str, Any]:
    """Re-derive one extraction from the preserved bytes and hold it against the stored answer.

    Same extractor version: the result must be byte-identical (``ALREADY_STORED``); a different
    result raises ``FingerprintConflict`` — non-determinism is an error, not a new version. A new
    extractor version has a new fingerprint and is stored beside the old answer, which stays.
    """
    preserved = open_preserved_pack(preservation_root, identifier)
    if workspace.ledger().state(fetch_id) != "RAW_PRESERVED":
        raise NotPreserved(f"{fetch_id} is not RAW_PRESERVED")
    record, body = preserved.fetch_record(fetch_id), preserved.body(fetch_id)
    extracted = extractor.run(body, body_sha256=record["body_sha256"], **_extraction_arguments(record))
    fingerprint = extraction_fingerprint(extractor, record)
    stored = workspace.layer_store().put(
        extraction.STAGE, fingerprint, extracted.payload,
        provenance={"fetch_id": fetch_id, "replay": True, "software_version": __version__}, now=now,
    )
    return {
        "fetch_id": fetch_id, "extractor": extractor.stage_version, "fingerprint": fingerprint,
        "artifact_id": stored.artifact_id, "status": stored.status,
        "payload_sha256": sha256_bytes(extracted.payload),
    }
