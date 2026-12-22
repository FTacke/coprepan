"""Local-first operation against a temporary outage of the preservation share (CPD-0068).

The share stays the only preservation target: ``RAW_PRESERVED`` means a verified master on it, and nothing here writes that state.
What this module answers is the *local* state of a sealed pack that is still ``PRESERVATION_PENDING``:

``DUAL``   the sealed pack and its index lie in the runtime workspace **and** a copy of both lies in the spool, each recorded by the
           spool with the digest of the sealed manifest, on a volume other than the runtime's (a second, independent local copy;
           on this workstation C: NVMe and D: USB, measured 2026-12-20). Bounded by capacity (``LocalFirstPolicy``).
``SINGLE`` anything less: the workspace copy only, a spool record missing, a copy whose size or digest does not match, or a spool
           on the runtime's own volume. Bounded by the unchanged ``pending`` section of the resource policy.

A dual-copy pack is **acquired, not preserved**: it is never reported as preserved, never released, never a reason to delete
anything. A unit whose items are dual-copy is a *local* unit (``LOCAL_VERIFIED``), processed with that basis recorded, and
superseded by the regular unit once every item is ``RAW_PRESERVED`` (CPD-0068 §3).
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Iterable, Mapping

from . import core_pipeline, outage_spool, pack
from .canonical import sha256_file

DUAL = "DUAL"
SINGLE = "SINGLE"
LOCAL_VERIFIED = "LOCAL_VERIFIED"          # the raw basis of a local unit: two verified local copies, not preserved
RAW_PRESERVED = "RAW_PRESERVED"            # the raw basis of a regular unit: a verified master on the share
AREAS = (core_pipeline.AREA_PACKS, core_pipeline.AREA_INDEXES)


def volume_id(path: Path) -> int | None:
    """The volume a path lies on (``st_dev``: the volume serial number on Windows), or ``None`` when it cannot be read."""
    try:
        return os.stat(path).st_dev
    except OSError:
        return None


def independent_volumes(runtime: Path | None, spool: Path | None) -> bool:
    """Whether the spool lies on another volume than the runtime workspace. Unknown is ``False`` (fail-closed). A volume is not a
    physical device: two partitions of one disk differ here and are still one device -- the run report records the devices."""
    if runtime is None or spool is None:
        return False
    a, b = volume_id(Path(runtime)), volume_id(Path(spool))
    return a is not None and b is not None and a != b


def spool_records(spool_root: Path, identifier: str) -> dict[str, dict[str, Any]]:
    """``{area: pending record}`` the spool holds for the two objects of a pack (missing areas are absent)."""
    out: dict[str, dict[str, Any]] = {}
    for area in AREAS:
        path = outage_spool._record_path(Path(spool_root), area, identifier)
        if path.is_file():
            try:
                record = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
            if record.get("schema") == outage_spool.SPOOL_RECORD_SCHEMA and record.get("object_id") == identifier and record.get("area") == area:
                out[area] = record
    return out


def copy_state(workspace: core_pipeline.Workspace, spool_root: Path | None, identifier: str, *, verify: bool = False,
               volumes_checked: bool = False) -> dict[str, Any]:
    """The local copy state of one sealed pack: ``{"state": DUAL|SINGLE, "why": ..., "objects": {...}}``.

    Without ``verify`` (a bound check, many packs): both spool records exist, name the digests of the sealed manifest, and both spool
    files exist with the recorded size -- no byte is read. With ``verify`` (before a local unit names the pack): the workspace pack is
    verified against its sealed manifest and both spool copies are re-hashed.

    ``volumes_checked``: the caller has already established that the spool lies on another volume (:func:`split` does it once for a
    whole list); the two ``stat`` calls of the volume check are not repeated per pack."""
    if spool_root is None:
        return {"state": SINGLE, "why": "no spool"}
    if not volumes_checked and not independent_volumes(workspace.root, spool_root):
        return {"state": SINGLE, "why": "the spool is not on a volume of its own"}
    try:
        manifest = (pack.verify_sealed(workspace.packs, identifier) if verify
                    else pack._manifest(pack._paths(workspace.packs, identifier), identifier))    # the seal record only, no byte of the pack
    except (pack.PackError, OSError, ValueError, KeyError) as error:
        return {"state": SINGLE, "why": f"the sealed pack: {type(error).__name__}"}
    expected = {core_pipeline.AREA_PACKS: manifest["pack_sha256"], core_pipeline.AREA_INDEXES: manifest["index_sha256"]}
    records = spool_records(spool_root, identifier)
    objects: dict[str, Any] = {}
    for area in AREAS:
        record = records.get(area)
        if record is None:
            return {"state": SINGLE, "why": f"no spool record for {area}"}
        if record["sha256"] != expected[area]:
            return {"state": SINGLE, "why": f"the spool record of {area} names another digest"}
        copy = Path(spool_root) / record["spool_relative_path"]
        try:
            if verify:
                digest, size = sha256_file(copy)
                if (digest, size) != (record["sha256"], record["size_bytes"]):
                    return {"state": SINGLE, "why": f"the spool copy of {area} does not hash"}
            elif copy.stat().st_size != record["size_bytes"]:
                return {"state": SINGLE, "why": f"the spool copy of {area} has another size"}
        except OSError as error:
            return {"state": SINGLE, "why": f"the spool copy of {area}: {type(error).__name__}"}
        objects[area] = {"sha256": record["sha256"], "bytes": record["size_bytes"], "spooled_at": record["spooled_at"]}
    return {"state": DUAL, "why": None, "objects": objects, "verified": verify}


def pending_record_names(spool_root: Path) -> set[str]:
    """The file names in ``<spool>/state/pending`` (one listing, no file read); empty when there is no such directory."""
    try:
        return set(os.listdir(Path(spool_root) / "state" / "pending"))
    except OSError:
        return set()


def has_both_records(names: set[str], identifier: str) -> bool:
    """Whether the listing holds a record file for each of the pack's two objects (``raw--<id>.json`` and ``raw_index--<id>.json``; a record
    of the older naming, ``<id>.json``, is accepted for either area -- :func:`copy_state` then decides). No file is read."""
    legacy = f"{identifier}.json" in names
    return all(legacy or outage_spool.record_name(area, identifier) in names for area in AREAS)


def split(workspace: core_pipeline.Workspace, spool_root: Path | None, identifiers: Iterable[str]) -> tuple[list[str], list[str]]:
    """``(dual, single)``: the packs with a second local copy (unverified check) and those without.

    Cheap where it can be (CPD-0068, review #6): no spool, an empty ``state/pending`` or a spool on the runtime's own volume make every
    pack single-copy without a read per pack; the volume check is made once, not per pack; and a pack that has no record *file name* for one
    of its two objects in the one directory listing is single-copy without opening its seal."""
    ids = list(identifiers)
    if not ids or spool_root is None:
        return [], ids
    names = pending_record_names(spool_root)
    if not names or not independent_volumes(workspace.root, spool_root):
        return [], ids
    dual, single = [], []
    for identifier in ids:
        if has_both_records(names, identifier) and copy_state(workspace, spool_root, identifier, volumes_checked=True)["state"] == DUAL:
            dual.append(identifier)
        else:
            single.append(identifier)
    return dual, single


def spool_policy(resource_policy: Any) -> outage_spool.SpoolPolicy | None:
    """The spool policy of the intake and of the worker under local-first operation: the ceiling of ``local_first.spool_max_gib`` and
    the free-space floor of ``free_space_floor_gib.SPOOL`` -- one policy for both writers (before CPD-0068 the intake used the
    canary's 10 GiB / 20 GiB and the manual drain 50 GiB / the policy floor). ``None`` without a ``local_first`` section: the caller
    keeps what it used before."""
    local = getattr(resource_policy, "local_first", None)
    if local is None:
        return None
    return outage_spool.SpoolPolicy(min_free_bytes=resource_policy.free_space_floor_bytes["SPOOL"], max_spool_bytes=local.spool_max_bytes)


def summary(workspace: core_pipeline.Workspace, spool_root: Path | None, identifiers: Iterable[str]) -> Mapping[str, Any]:
    dual, single = split(workspace, spool_root, identifiers)
    return {"dual_copy": len(dual), "single_copy": len(single)}


__all__ = ["DUAL", "SINGLE", "LOCAL_VERIFIED", "RAW_PRESERVED", "independent_volumes", "volume_id", "spool_records", "copy_state", "split",
           "pending_record_names", "has_both_records", "summary"]
