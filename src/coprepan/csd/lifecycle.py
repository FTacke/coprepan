"""The lifecycle rule for working states of a CSD store: which frozen states must be kept, and which an operator MAY take out of
service. A plan only -- this module removes, moves and rewrites nothing.

A continuous intake freezes one working state per intake (96 a day at a 15-minute rhythm). Each state is small (its binding
files and manifest; the parts are shared), but the list grows. The rule (start value ``keep_last=8``, a PROPOSAL until the
operator decides it):

* kept always, whatever their age: every ``release`` (and every state a release was frozen from or continues: its
  ``previous_release``, ``provenance.from_state``); every state pinned in ``STATE_PINS.jsonl`` (scientifically used, a
  qualification or reproducibility state, a recovery point -- one line per pin: state, reason, by, at); the work index's head
  and the state of a begun journal entry (recovery); the last ``keep_last`` working states by freeze time;
* everything else is a CANDIDATE: taking it out of service is a recorded operator decision and, like a retirement, a move,
  never an erasure. A pinned state can only be released by removing its pin, which is the pinning party's decision.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Iterable, Mapping

from .store import Store, utc_now

PINS = "STATE_PINS.jsonl"
KEEP_LAST_PROPOSAL = 8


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
         sizes: bool = True) -> dict[str, Any]:
    """``recovery``: states a work index needs (its head, a begun intake's state). ``protected``: further states and why (a
    caller's list, e.g. qualification states). Returns every state with its reason to be kept, and the candidates. A caller that
    has read the manifests passes them; one that needs no ``candidate_bytes`` passes ``sizes=False`` (a look at every file of
    every candidate, expensive over a share)."""
    if manifests is None:
        manifests = {}
        for s in store.states():
            manifests[s] = json.loads((store.release_dir(s) / "CSD_RELEASE.json").read_text(encoding="utf-8"))
    keep: dict[str, list[str]] = {}

    def hold(state: str | None, why: str) -> None:
        if state and state in manifests:
            keep.setdefault(state, []).append(why)

    for s, m in manifests.items():
        if m.get("freeze_kind") == "release":
            hold(s, "release")
            hold(m.get("previous_release"), f"continued by release {s}")
            hold((m.get("provenance") or {}).get("from_state"), f"release {s} frozen from it")
    for s, recs in pins(store).items():
        hold(s, "pinned: " + "; ".join(r["reason"] for r in recs))
    for s in recovery:
        hold(s, "work index head / begun intake (recovery)")
    for s, why in (protected or {}).items():
        hold(s, f"protected: {why}")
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


__all__ = ["plan", "pin", "pins", "PINS", "KEEP_LAST_PROPOSAL"]
