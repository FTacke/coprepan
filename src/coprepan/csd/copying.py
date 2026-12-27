"""The controlled copy (backup, restore, relocation to another volume) of a CSD store: the store's files, never its copy state,
followed by the new copy's own physical verification.

Copy state -- ``COPY_ID``, ``COPY_ID.binding.json``, ``EVIDENCE.jsonl``, ``seals/``, set-aside ``*.inherited-*`` files, the
writer lock and its recovery records -- belongs to one physical copy (contract section 9.2, revision-4 candidate R4.8). It is
not copied: the new copy starts with NO_COPY_ID, a gated reader refuses it, and ``verify`` gives it its own id and evidence by
reading every object of the states asked for (``full``). So a backup or a restore made with this procedure never inherits the
source's evidence, and a restore to the same path as a lost original is a new copy, not the old one. A copy made any other way
(a file-level backup tool, a directory duplicate) is recognised by the copy binding (INHERITED) where the file system gives a
file identity; detecting every external copy is not promised.

The source is read under its writer lock (no intake writes meanwhile; readers are not disturbed). The destination must not
exist. Nothing at the source is changed apart from the lock file's coming and going.
"""

from __future__ import annotations

import shutil
import time
from pathlib import Path
from typing import Any, Callable, Iterable

from ..ordered_threads import ordered_map
from .store import Store, StoreError

COPY_STATE_NAMES = ("COPY_ID", "COPY_ID.binding.json", "EVIDENCE.jsonl", ".writer.lock", ".writer.lock.released",
                    ".writer.lock.recovery", ".writer.lock.recovery.done", ".writer.lock.recovery.jsonl")


def _is_copy_state(rel: Path) -> bool:
    name = rel.name
    if rel.parts and rel.parts[0] in ("seals", "tmp"):
        return True
    return name in COPY_STATE_NAMES or ".inherited-" in name or name.startswith(".writer.lock.stale-") \
        or name.endswith(".tmp")


def verification_order(store: Store) -> list[tuple[str, str]]:
    """The frozen states of ``store`` in the order a time-bounded verification takes them, each with its tier (2026-12-22):

    ``release``  every release and what the lifecycle rule keeps for it (the release it continues, the state it was frozen from)
                 and every pinned state -- the states a release or a reproduction stands on;
    ``base``     every state that starts a chain (no previous state). The states BETWEEN a chain's start and a release are not in this
                 tier: every state names its predecessor, so a release frozen from the current head would make the whole history
                 (440 states on 2026-12-22) exempt from the time budget, and the daily copy would again never finish;
    ``head``     the newest working state by freeze time;
    ``other``    every remaining state, newest first.
    """
    import json

    from . import lifecycle

    states = store.states()

    def manifest_of(state: str) -> tuple[str, Any]:                    # in a thread: one small file per state
        return state, json.loads((store.release_dir(state) / "CSD_RELEASE.json").read_text(encoding="utf-8"))

    manifests = dict(ordered_map(manifest_of, states))
    # strict=False: ordering a verification must not refuse a damaged store (the verification itself names the damage)
    kept = lifecycle.plan(store, keep_last=0, manifests=manifests, sizes=False, strict=False)["kept"]
    tier: dict[str, str] = {s: "release" for s in lifecycle.release_tier(kept)}

    def parents(s: str) -> list[str]:
        m = manifests[s]
        return [p for p in (m.get("previous_release"), (m.get("provenance") or {}).get("from_state")) if p in manifests]

    for s in states:
        if not parents(s):
            tier.setdefault(s, "base")
    newest = sorted(states, key=lambda s: (manifests[s].get("frozen_utc") or "", s), reverse=True)
    for s in newest:
        if s not in tier:
            tier[s] = "head"
            break
    rank = {"release": 0, "base": 1, "head": 2, "other": 3}
    return sorted(((s, tier.get(s, "other")) for s in states), key=lambda x: (rank[x[1]], newest.index(x[0])))


def copy_store(source: Path | str, destination: Path | str, *, states: Iterable[str] | None = None,
               verify_copy: bool = True, verify_budget_seconds: float | None = None,
               stop: Callable[[], str | None] | None = None) -> dict[str, Any]:
    """Copy ``source`` to ``destination`` (which must not exist) and verify the copy for ``states`` (default: every frozen
    state). Returns what was copied, left out and verified; ``ok`` only if every state asked for was verified and passed.

    The verification (``verify.verify_states``, 2026-12-22) reads each distinct object of the copy ONCE: the states are verified one
    after the other on the copy's own evidence of this run (an object hashed for an earlier state is not hashed again; a part's
    rows are checked once per object), so "every object that any verified state references has been read and its digest checked on
    this copy" holds exactly as before, at the cost of one pass over the union instead of one per state. States are taken in
    ``verification_order`` (release-pinned, base, head, others). ``verify_budget_seconds`` bounds the time spent on the ``other``
    tier: the release, base and head states are always verified; whatever the budget leaves out is named in ``not_verified``
    (and ``complete`` is false), never claimed. ``ok`` then means: those required states passed and nothing failed."""
    from . import verify as V

    src, dst = Path(source), Path(destination)
    if dst.exists():
        raise StoreError(f"{dst}: the destination exists; a copy is made into a new directory only")
    store = Store(src)
    started = time.perf_counter()
    copied = left_out = nbytes = 0
    with store.writer(f"copy to {dst.name}"):
        for path in sorted(src.rglob("*")):
            rel = path.relative_to(src)
            if path.is_dir():
                continue
            if _is_copy_state(rel):
                left_out += 1
                continue
            target = dst / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(path, target)
            nbytes += path.stat().st_size
            copied += 1
    copy_seconds = round(time.perf_counter() - started, 3)
    out: dict[str, Any] = {"source": str(src), "destination": str(dst), "files_copied": copied, "bytes_copied": nbytes,
                           "copy_state_left_out": left_out, "copy_seconds": copy_seconds}
    if not verify_copy:
        return {**out, "verified": {}, "ok": False, "note": "not verified: a gated reader refuses this copy until verify runs"}
    copy = Store(dst)
    if states is not None:
        order = [(s, "asked") for s in states]
        required = len(order)
    else:
        order = verification_order(copy)
        required = sum(1 for _s, tier in order if tier != "other")
    run = V.verify_states(copy, [s for s, _t in order], stop=stop, max_seconds=verify_budget_seconds, must=required)
    tiers = dict(order)
    verified = {}
    for state, res in run["results"].items():
        verified[state] = {"ok": bool(res.get("ok")), "tier": tiers[state], "copy_binding": res.get("copy_binding"),
                           "seconds": res.get("seconds")}
    required_states = [s for s, _t in order[:required]]
    required_ok = bool(required_states) and all(verified.get(s, {}).get("ok") for s in required_states)
    fixity = [r.get("fixity") or {} for r in run["results"].values()]
    return {**out, "copy_id": Store(dst).copy_id, "verified": verified, "failed": run["failed"],
            "not_verified": [{"state": s, "tier": tiers[s]} for s in run["not_verified"]], "stopped": run["stopped"],
            "complete": run["ok"], "verification_seconds": run["seconds"],
            "verification": {"mode": "one pass over the union of the objects (verify_states): evidence of this run on this copy "
                                     "reused across states; content checked once per (content digest, object)",
                             "objects_hashed": sum(f.get("checked", 0) for f in fixity),
                             "objects_reused": sum(f.get("reused", 0) for f in fixity),
                             "bytes_hashed": sum(f.get("bytes_read", 0) for f in fixity)},
            "ok": required_ok and not run["failed"]}


__all__ = ["copy_store", "verification_order", "COPY_STATE_NAMES"]
