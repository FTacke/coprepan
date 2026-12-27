"""The lifecycle rule for working states of a CSD store: which frozen states must be kept, and which an operator MAY take out of
service. A plan only -- this module removes, moves and rewrites nothing.

A continuous intake freezes one working state per intake (96 a day at a 15-minute rhythm). Each state is small (its binding
files and manifest; the parts are shared), but the list grows. The rule (start value ``keep_last=8``, a PROPOSAL until the
operator decides it):

* kept always, whatever their age: every ``release`` and every state a release manifest names (``previous_release``,
  ``provenance.from_state``, any other mention); every chain start (a state with no predecessor); every declared restatement
  and the state it restates (scientific evidence: rows unchanged, one declared change); every state pinned in
  ``STATE_PINS.jsonl`` (scientifically used, a
  qualification or reproducibility state, a recovery point -- one line per pin: state, reason, by, at); the work index's head
  and the state of a begun journal entry (recovery); the last ``keep_last`` working states by freeze time;
* everything else is a CANDIDATE: taking it out of service is a recorded operator decision and, like a retirement, a move,
  never an erasure. A pinned state can only be released by removing its pin, which is the pinning party's decision.

The plan FAILS CLOSED (:class:`LifecycleRefused`, no candidate at all): when a manifest cannot be read, when a release the registry
recorded is missing or is not the manifest recorded, or when a release names a predecessor the store does not hold.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Iterable, Mapping

from .identity import sha256_file
from .store import Store, utc_now

PINS = "STATE_PINS.jsonl"
KEEP_LAST_PROPOSAL = 8
CHAIN_START = "chain start (no previous state)"
RESTATEMENT = "declared restatement"
EVIDENCE_REASONS = (CHAIN_START, RESTATEMENT)      # kept for retention; they are no release tier of the verification order


class LifecycleRefused(RuntimeError):
    """The release dependencies cannot be established: nothing may be called a candidate."""


def release_tier(kept: Mapping[str, list[str]]) -> list[str]:
    """The kept states a release, a reproduction or a recovery stands on (a chain start or a restatement alone is not one)."""
    return [s for s, reasons in kept.items() if any(not str(r).startswith(EVIDENCE_REASONS) for r in reasons)]


def read_manifests(store: Store) -> dict[str, dict[str, Any]]:
    out: dict[str, dict[str, Any]] = {}
    for s in store.states():
        try:
            manifest = json.loads((store.release_dir(s) / "CSD_RELEASE.json").read_text(encoding="utf-8"))
        except (OSError, ValueError) as error:
            raise LifecycleRefused(f"{s}: its release record cannot be read ({type(error).__name__}: {str(error)[:150]}): whether it "
                                   "is a release, and what it names, is unknown -- no candidate is named") from None
        if not isinstance(manifest, dict) or manifest.get("freeze_kind") not in ("release", "working_state"):
            raise LifecycleRefused(f"{s}: its release record states no known freeze_kind -- no candidate is named")
        out[s] = manifest
    return out


def _check_releases(store: Store, manifests: Mapping[str, Mapping[str, Any]]) -> None:
    """Every release the registry recorded is in the store as recorded, and holds what it continues."""
    recorded: dict[str, str] = {}
    try:
        for epoch in store.registry_epochs():
            for raw in epoch:
                if b'"RELEASE"' in raw:
                    event = json.loads(raw)
                    if event.get("event") == "RELEASE" and event.get("freeze_kind") == "release":
                        recorded[event["release_id"]] = event.get("csd_manifest_sha256", event.get("manifest_sha256"))
    except (OSError, ValueError, KeyError) as error:
        raise LifecycleRefused(f"the registry cannot be read ({type(error).__name__}): the releases are unknown") from None
    for release, sha in recorded.items():
        path = store.release_dir(release) / "CSD_RELEASE.json"
        if release not in manifests or sha256_file(path) != sha:
            raise LifecycleRefused(f"release {release}: the registry recorded it, the store does not hold that release record -- what "
                                   "it names is unknown, no candidate is named")
    for release, m in manifests.items():
        if m.get("freeze_kind") != "release":
            continue
        for named in (m.get("previous_release"), (m.get("provenance") or {}).get("from_state")):
            if named and named not in manifests:
                raise LifecycleRefused(f"release {release} names {named}, which the store does not hold -- no candidate is named")


def _strings(value: Any):
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for k, v in value.items():
            yield k
            yield from _strings(v)
    elif isinstance(value, list):
        for v in value:
            yield from _strings(v)


def pins(store: Store) -> dict[str, list[dict[str, Any]]]:
    path = store.root / PINS
    out: dict[str, list[dict[str, Any]]] = {}
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                rec = json.loads(line)
                out.setdefault(rec["state"], []).append(rec)
    return out


def pin(store: Store, state: str, *, reason: str, by: str) -> dict[str, Any]:
    """Pin a frozen state (append-only). A pin names why and who; it protects the state from every lifecycle plan."""
    if state not in store.states():
        raise ValueError(f"{state} is not frozen in this store")
    if not reason.strip() or not by.strip():
        raise ValueError("a pin names its reason and who pins")
    rec = {"state": state, "reason": reason, "by": by, "at": utc_now()}
    with open(store.root / PINS, "a", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps(rec, sort_keys=True) + "\n")
    return rec


def plan(store: Store, *, keep_last: int = KEEP_LAST_PROPOSAL, recovery: Iterable[str] = (),
         protected: Mapping[str, str] | None = None, manifests: Mapping[str, Mapping[str, Any]] | None = None,
         sizes: bool = True, strict: bool = True) -> dict[str, Any]:
    """``recovery``: states a work index needs (its head, a begun intake's state). ``protected``: further states and why (a
    caller's list, e.g. qualification states). Returns every state with its reason to be kept, and the candidates. A caller that
    has read the manifests passes them; one that needs no ``candidate_bytes`` passes ``sizes=False`` (a look at every file of
    every candidate, expensive over a share). ``strict=False``: only for a caller that orders work and names no candidate."""
    if manifests is None:
        manifests = read_manifests(store)
    if strict:
        _check_releases(store, manifests)
    keep: dict[str, list[str]] = {}

    def hold(state: str | None, why: str) -> None:
        if state and state in manifests:
            keep.setdefault(state, []).append(why)

    for s, m in manifests.items():
        if m.get("freeze_kind") == "release":
            hold(s, "release")
            hold(m.get("previous_release"), f"continued by release {s}")
            hold((m.get("provenance") or {}).get("from_state"), f"release {s} frozen from it")
            named = {m.get("previous_release"), (m.get("provenance") or {}).get("from_state"), s}
            for other in sorted(set(_strings(m)) - named):
                hold(other, f"named by release {s}")
    for s, recs in pins(store).items():
        hold(s, "pinned: " + "; ".join(r["reason"] for r in recs))
    for s in recovery:
        hold(s, "work index head / begun intake (recovery)")
    for s, why in (protected or {}).items():
        hold(s, f"protected: {why}")
    for s, m in manifests.items():                          # after the reasons of releases, pins and recovery
        provenance = m.get("provenance") or {}
        if not m.get("previous_release") and not provenance.get("from_state"):
            hold(s, CHAIN_START)
        if provenance.get("builder") == "restate" or "restatement" in str(provenance.get("kind") or ""):
            why = f"{RESTATEMENT} ({provenance.get('decision') or 'no decision named'})"
            hold(s, why)
            hold(provenance.get("from_state"), f"{RESTATEMENT} {s} restates it")
    working = sorted((s for s, m in manifests.items() if m.get("freeze_kind") != "release"),
                     key=lambda s: (manifests[s].get("frozen_utc") or "", s))
    for s in working[-keep_last:] if keep_last > 0 else []:
        hold(s, f"one of the last {keep_last} working states")
    candidates = [s for s in working if s not in keep]
    return {"rule": {"keep_last": keep_last, "status": "PROPOSAL" if keep_last == KEEP_LAST_PROPOSAL else "PARAMETER"},
            "states": len(manifests), "kept": {s: keep[s] for s in sorted(keep)}, "candidates": candidates,
            "candidate_bytes": sum(sum(p.stat().st_size for p in store.release_dir(s).iterdir() if p.is_file())
                                   for s in candidates) if sizes else None,
            "action": "none: taking a candidate out of service is a recorded operator decision (a move, never an erasure)"}


__all__ = ["plan", "pin", "pins", "read_manifests", "release_tier", "LifecycleRefused", "PINS", "KEEP_LAST_PROPOSAL", "CHAIN_START", "RESTATEMENT"]
