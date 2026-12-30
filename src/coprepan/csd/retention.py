"""Retention of the press CSD: a planner with an exact list, and a guarded, bounded, restartable execution (audit closure
2026-12-22, order section 8 and the CSD-7/OPS-2/OPS-1 findings; CO.RA.PAN's twin follows the same rule in its own code).

Nothing was ever retired: the daily compaction (``compaction.run_due``) writes cluster-pure segments and leaves its staging inputs
in place (767 compacted segments, 0 retired on 2026-12-22), and every 15-minute intake freezes another working state (about 440 of
them, 1-2 MB of binding files each). The contract (section 6.1, 14 point 2) makes retirement an operator decision and never
automatic; it leaves each corpus's retention rule open. This module is the mechanism that decision needs -- and ships NO period.

The rule, one for both corpora in meaning:

1. **Compaction** (``compaction.compact``) merges small staging segments into cluster-pure ones; every part's rows are compared with
   the input's before the output is registered; no frozen state is touched. It is not a retirement.
2. **Never a candidate**: a segment bound by any release (or by a state a release continues, was frozen from, or a pin protects), by
   any RETAINED working state (the work index's head, a begun intake, the last ``keep_last`` states, the states frozen within the
   last ``retain_days`` days), or whose compacted form is not yet protected (present in a complete, verified BACKUP copy that is
   itself preserved on PRESERVATION). A working state is never a candidate unless a complete, verified copy holds it with the very
   manifest and binding files the store holds.
3. **Retirement is a separate step**: :func:`plan` (read-only; the only default) lists exactly which states and segments, their
   bytes, the reason for each and the proof of recoverability; :func:`execute` acts only under a recorded operator decision that
   names the rule (``retain_days``, ``keep_last``; there is no default period -- :func:`effects` shows 7, 30 and 90 days).
4. **Restartable, bounded, never a hold**: every move is atomic and journalled (``STATE_RETIREMENTS.jsonl``); a run stops at its time
   budget and the next one continues; a held writer lock gives ``BLOCKED_LOCK`` and nothing is done; nothing here creates a status
   that only a person can lift. Nothing is deleted: a state moves to an archive directory on the same volume (outside the store, so
   that the daily copy no longer carries it) and :func:`restore_state` brings it back; a segment moves to ``retired/`` through the
   contract's own ``Store.retire`` (a ``RETIRE`` event), which refuses a part without another available location.

What this does to the protection copies: they are never touched. The copies made before a retirement still hold the retired
states and objects (none is removed today, CPD-0083); a dated copy made after it no longer carries the retired states and carries the
retired segments in ``retired/`` as before. The lasting copy (CPD-0089) keeps the retired states and moves the segments likewise.
Once the earlier dated copies are released, the archive on the workspace volume and the lasting copies are what holds them.
"""

from __future__ import annotations

import datetime as _dt
import json
import os
import sqlite3
import time
from contextlib import ExitStack
from pathlib import Path
from typing import Any, Callable, Iterable, Mapping

from . import backup as B
from . import backup_verify, compaction, lifecycle
from .identity import canonical, sha256_bytes, sha256_file
from .store import Store, StoreError, utc_now

SCHEMA = "coprepan-csd-retention-plan/v1"
DECISION_SCHEMA = "coprepan-csd-retention-decision/v1"
JOURNAL = "STATE_RETIREMENTS.jsonl"
SCENARIO_DAYS = (7, 30, 90)                  # SHOWN to the operator; never a default of any call
EXTRA_SCENARIO_DAYS = (1, 2, 3)              # informative only: the store is five days old, so 7/30/90 show nothing yet
STATE_FILES = ("CSD_RELEASE.json", "CORPUS_SPEC.json", "TYPES.json", "SEGMENTS.parquet", "PARTS.parquet", "DOCUMENTS.parquet",
               "GROUPS.parquet")
SCOPES = ("states", "segments")
SEGMENT_BATCH = 50


class RetentionRefused(RuntimeError):
    """A retirement that is refused before anything is touched (no decision, a decision that names another rule, a bad archive)."""


# --- small readers -------------------------------------------------------------------------------------------------------------------


def _parse(value: Any) -> _dt.datetime | None:
    try:
        moment = _dt.datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    return moment if moment.tzinfo else moment.replace(tzinfo=_dt.timezone.utc)


def _iso(moment: _dt.datetime) -> str:
    return moment.astimezone(_dt.timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def recovery_states(index_path: Path | str | None) -> list[str]:
    """The work index's head and the state of a begun intake (read-only), which no retention ever takes."""
    if index_path is None or not Path(index_path).exists():
        return []
    db = sqlite3.connect(f"file:{Path(index_path).as_posix()}?mode=ro", uri=True, timeout=10)
    try:
        out = []
        head = db.execute("SELECT value FROM meta WHERE key='head'").fetchone()
        if head:
            out.append(json.loads(head[0])["state"])
        out += [s for (s,) in db.execute("SELECT state_id FROM journal WHERE status='BEGUN'")]
        return out
    finally:
        db.close()


def _state_files(store: Store, state: str) -> dict[str, int]:
    d = store.release_dir(state)
    return {e.name: e.stat().st_size for e in os.scandir(d) if e.is_file()}


def _bound_segments(store: Store, state: str) -> set[str]:
    import pyarrow.parquet as pq

    return set(pq.read_table(store.release_dir(state) / "SEGMENTS.parquet", columns=["segment"]).column("segment").to_pylist())


def preserved_copies(backup_root: Path | str) -> dict[str, set[str]]:
    """``{date: {BACKUP copy ids}}`` of the BACKUP copies the local-first preserve step records as transferred to PRESERVATION
    (``preserve_log.jsonl`` and ``preserve_state.json`` in the backup root; local files, the share is NOT read)."""
    root = Path(backup_root)
    out: dict[str, set[str]] = {}

    def add(rec: Any) -> None:
        if isinstance(rec, dict) and rec.get("date") and rec.get("backup_copy_id"):
            out.setdefault(str(rec["date"]), set()).add(str(rec["backup_copy_id"]))

    state = root / "preserve_state.json"
    if state.is_file():
        try:
            add((json.loads(state.read_text(encoding="utf-8")) or {}).get("last_preserved"))
        except (OSError, ValueError):
            pass
    log = root / "preserve_log.jsonl"
    if log.is_file():
        with open(log, "r", encoding="utf-8") as handle:
            for raw in handle:
                if '"preserved"' not in raw:
                    continue
                try:
                    event = json.loads(raw)
                except ValueError:
                    continue
                if event.get("outcome") in ("PRESERVED", "ALREADY_PRESERVED"):
                    add(event.get("preserved"))
    return out


def reference_copy(backup_root: Path | str | None, *, require_preservation: bool = True) -> dict[str, Any]:
    """The newest verified BACKUP copy that may serve as the proof of recoverability: every state of it verified
    (``verification_complete``) and -- unless ``require_preservation`` is off -- the very copy PRESERVATION holds (by its copy id,
    from the local preserve record; the share is not read here). ``{"copy": None, "rejected": [...]}`` when there is none."""
    out: dict[str, Any] = {"copy": None, "rejected": [], "share_checked": False,
                           "preservation_basis": "preserve_state.json / preserve_log.jsonl of the backup root (local); the share is not read"}
    if backup_root is None or not Path(backup_root).is_dir():
        out["rejected"].append({"why": "no backup root"})
        return out
    root = Path(backup_root)
    preserved = preserved_copies(root)
    for name in B.verified_names(root):
        rec = B.read_record(root / name) or {}
        complete = bool(rec.get("verification_complete", True))        # a record from before the field is of a complete copy
        is_preserved = str(rec.get("copy_id")) in preserved.get(name, set())
        if name == B.LASTING:                                           # the same copy on both sides grows: only the same content counts
            from . import lasting, preserve

            is_preserved = lasting.pending_since(rec, preserve.read_state(root).get("last_preserved") or {}) is None
        if not complete:
            out["rejected"].append({"date": name, "why": f"{len(rec.get('not_verified') or [])} state(s) not verified (verification_complete false)"})
        elif require_preservation and not is_preserved:
            out["rejected"].append({"date": name, "why": "complete and verified, but not (yet) preserved on PRESERVATION"})
        else:
            out["copy"] = {"date": name, "store": str(root / name / B.COPY_DIR), "record_at": rec.get("at"), "copy_id": rec.get("copy_id"),
                           "verified_states": sorted({s for s, v in (rec.get("verified") or {}).items() if v.get("ok")}
                                                     | set(rec.get("carried") or {})),
                           "carried_states": len(rec.get("carried") or {}),
                           "preserved": is_preserved, "record": {k: rec.get(k) for k in ("verified", "carried", "at", "date", "reverify_days")}}
            break
    return out


# --- facts ---------------------------------------------------------------------------------------------------------------------------


def gather(store: Store, *, index_path: Path | str | None = None, protected: Mapping[str, str] | None = None,
           backup_root: Path | str | None = None, require_preservation: bool = True) -> dict[str, Any]:
    """Everything a rule is evaluated on, read once and read-only: the states with their manifests, ages, bytes and bound segments,
    the lifecycle's keep reasons, the compacted inputs and the reference copy. Takes no lock and writes nothing."""
    states = store.states()
    manifests = lifecycle.read_manifests(store)                  # fails closed (LifecycleRefused)
    frozen = {s: _parse(manifests[s].get("frozen_utc")) for s in states}
    recovery = recovery_states(index_path)
    base = lifecycle.plan(store, keep_last=0, recovery=recovery, protected=protected)
    files = {s: _state_files(store, s) for s in states}
    return {"store": store, "states": states, "manifests": manifests, "frozen": frozen, "bound": {s: _bound_segments(store, s) for s in states},
            "files": files, "bytes": {s: sum(f.values()) for s, f in files.items()}, "kept0": base["kept"], "recovery": recovery,
            "compacted_inputs": compaction.compacted_inputs(store), "segments": store.segments(),
            "ref": reference_copy(backup_root, require_preservation=require_preservation),
            "backup_root": str(backup_root) if backup_root else None, "require_preservation": require_preservation}


def _family(reasons: list[str]) -> str | None:
    for why in reasons:
        if why == "release" or why.startswith("continued by release") or why.endswith("frozen from it"):
            return "release"
    if any(why.startswith("pinned") for why in reasons):
        return "pinned"
    return None


def state_proof(store: Store, ref_copy: dict[str, Any] | None, state: str, *, deep: bool = False,
                now: _dt.datetime | None = None) -> dict[str, Any]:
    """Is ``state`` recoverable from the reference copy, byte for byte? Needs: the state verified on that copy, or carried there
    on a full verification no older than the record's limit **when asked** (CPD-0079: a copy does not stay young), its manifest
    and binding files there with the same sizes (``deep``: the same SHA-256, read from both sides). ``{"ok": bool, "why": ...}``."""
    if not ref_copy:
        return {"ok": False, "why": "NO_REFERENCE_COPY: no complete, verified (and preserved) BACKUP copy"}
    verified = (ref_copy["record"].get("verified") or {}).get(state)
    carried = (ref_copy["record"].get("carried") or {}).get(state)
    if not carried and (not verified or not verified.get("ok")):
        return {"ok": False, "why": f"NOT_VERIFIED_ON_COPY: {state} is not among the states verified on the {ref_copy['date']} copy"}
    if carried:
        limit = float(ref_copy["record"].get("reverify_days") or backup_verify.REVERIFY_DAYS_DEFAULT)
        at = backup_verify._instant(carried.get("verified_utc"))
        if at is None or ((now or _dt.datetime.now(_dt.timezone.utc)) - at).total_seconds() > limit * 86400:
            return {"ok": False, "why": f"CARRIED_PROOF_TOO_OLD: the full verification {state} rests on "
                                        f"({carried.get('verified_utc')}) is older than {limit:g} days or has no time"}
    live, theirs = store.release_dir(state), Path(ref_copy["store"]) / "releases" / state
    for name in STATE_FILES:
        a, b = live / name, theirs / name
        if a.exists() != b.exists():
            return {"ok": False, "why": f"COPY_DIFFERS: {name} is {'missing on the copy' if a.exists() else 'only on the copy'}"}
        if not a.exists():
            continue
        if a.stat().st_size != b.stat().st_size or (name == "CSD_RELEASE.json" or deep) and sha256_file(a) != sha256_file(b):
            return {"ok": False, "why": f"COPY_DIFFERS: {name} is not the file the store holds"}
    how = (f"the copy carries the state's full verification of {carried.get('verified_utc')} (copy of {carried.get('verified_on')}, "
           "CPD-0079)" if carried else "the copy verified the state itself")
    return {"ok": True, "copy": ref_copy["date"], "copy_id": ref_copy["copy_id"], "basis": "deep: SHA-256 of every file on both sides; " + how
            if deep else "manifest SHA-256 and the sizes of the binding files; " + how}


# --- evaluation of one rule ----------------------------------------------------------------------------------------------------------


def evaluate(facts: dict[str, Any], *, retain_days: int, keep_last: int, now: _dt.datetime | None = None, assume_protected: bool = False,
             deep: bool = False, only_states: Iterable[str] | None = None, only_segments: Iterable[str] | None = None,
             cascade: bool = True) -> dict[str, Any]:
    """The rule on the facts. ``retain_days`` and ``keep_last`` have no default: they are the operator's rule.
    ``assume_protected``: what the rule WOULD allow once a complete, verified, preserved copy holds everything (for the effects
    table); otherwise the proof is the actual reference copy's. ``only_states`` / ``only_segments`` restrict the executable lists.
    ``cascade``: the segments are judged as if the states listed for retirement were gone (the plan's end state); the execution's
    segment phase turns it off, because it judges the states that are really still there."""
    if int(retain_days) < 1 or int(keep_last) < 0:
        raise ValueError("retain_days must be at least 1 and keep_last at least 0")
    store: Store = facts["store"]
    now = now or _dt.datetime.now(_dt.timezone.utc)
    states, manifests, frozen = facts["states"], facts["manifests"], facts["frozen"]
    working = sorted((s for s in states if manifests[s].get("freeze_kind") != "release"), key=lambda s: (manifests[s].get("frozen_utc") or "", s))
    last_n = set(working[-keep_last:]) if keep_last > 0 else set()
    cutoff = now - _dt.timedelta(days=retain_days)
    retained: dict[str, list[str]] = {}
    for s in states:
        reasons = list(facts["kept0"].get(s, []))
        if s in last_n:
            reasons.append(f"one of the last {keep_last} working states")
        if frozen[s] is None or frozen[s] > cutoff:
            reasons.append(f"frozen within the last {retain_days} days" if frozen[s] else "no frozen_utc: never retired")
        if reasons:
            retained[s] = reasons
    by_rule = [s for s in working if s not in retained]
    only = set(only_states) if only_states is not None else None
    proofs: dict[str, dict[str, Any]] = {}
    retire_states: list[str] = []
    blocked_states: dict[str, str] = {}
    for s in by_rule:
        if only is not None and s not in only:
            blocked_states[s] = "NOT_IN_THE_REVIEWED_PLAN"
            continue
        proofs[s] = {"ok": True, "basis": "assumed (effects table)"} if assume_protected else state_proof(store, facts["ref"]["copy"], s, deep=deep)
        if proofs[s]["ok"]:
            retire_states.append(s)
        else:
            blocked_states[s] = proofs[s]["why"]
    retiring = set(retire_states) if cascade else set()
    kept = [s for s in states if s not in retiring]
    binders: dict[str, list[str]] = {}
    for s in kept:
        for g in facts["bound"][s]:
            binders.setdefault(g, []).append(s)
    segs = facts["segments"]
    reasons: dict[str, dict[str, Any]] = {}
    unbound: list[str] = []
    for g in sorted(facts["compacted_inputs"]):
        if g not in segs or not store.available(g):
            continue
        who = binders.get(g)
        if not who:
            unbound.append(g)
            continue
        families = {_family(retained.get(b, [])) for b in who if b in retained}
        if families & {"release", "pinned"}:
            why = "BOUND_BY_RELEASE_OR_PINNED_STATE"
        elif any(b in retained for b in who):
            why = "BOUND_BY_RETAINED_STATE"
        else:
            why = "BOUND_BY_STATE_NOT_YET_RETIRABLE"
        reasons[g] = {"why": why, "binders": len(who)}
    ref = facts["ref"]["copy"]
    seg_candidates: list[dict[str, Any]] = []
    if unbound:
        parts_of = {g: [r["part_id"] for r in store._catalogue_rows(g, columns=["part_id"])] for g in unbound}
        holders: dict[str, list[str]] = {}
        wanted = set(unbound)
        for o, h in segs.items():
            if h.get("compacted_from") and store.available(o) and wanted & set(h["compacted_from"]):
                for r in store._catalogue_rows(o, columns=["part_id"]):
                    holders.setdefault(r["part_id"], []).append(o)
        protected_out: dict[str, bool] = {}

        def in_copy(o: str) -> bool:
            if o not in protected_out:
                path = Path(ref["store"]) / "objects" / o[:2] / f"{o}.parquet" if ref else None
                ok = bool(path and path.is_file() and path.stat().st_size == int(segs[o]["bytes"]))
                if ok and deep:
                    ok = sha256_file(path) == o
                protected_out[o] = ok
            return protected_out[o]

        sel = set(only_segments) if only_segments is not None else None
        for g in unbound:
            outs = {pid: holders.get(pid, []) for pid in parts_of[g]}
            if any(not v for v in outs.values()):
                reasons[g] = {"why": "NOT_COMPACTED: a part has no other available location", "binders": 0}
            elif not assume_protected and not all(any(in_copy(o) for o in v) for v in outs.values()):
                reasons[g] = {"why": "COMPACTED_FORM_NOT_PROTECTED: its replacement is not in a complete, verified, preserved copy", "binders": 0}
            elif sel is not None and g not in sel:
                reasons[g] = {"why": "NOT_IN_THE_REVIEWED_PLAN", "binders": 0}
            else:
                replaced_by = sorted({o for v in outs.values() for o in v if assume_protected or in_copy(o)})
                seg_candidates.append({"segment": g, "table": segs[g]["table"], "layer": segs[g]["layer"], "bytes": int(segs[g]["bytes"]),
                                       "parts": len(parts_of[g]), "replaced_by": replaced_by,
                                       "proof": ("assumed (effects table)" if assume_protected else
                                                 f"every part's compacted location is in the {ref['date']} copy (size" + (", SHA-256)" if deep else ")"))})
    by_reason: dict[str, dict[str, int]] = {}
    for g, r in reasons.items():
        k = r["why"].split(":")[0]
        e = by_reason.setdefault(k, {"segments": 0, "bytes": 0})
        e["segments"] += 1
        e["bytes"] += int(segs[g]["bytes"])
    return {"rule": {"retain_days": int(retain_days), "keep_last": int(keep_last), "evaluated_at": _iso(now)},
            "states": {"total": len(states), "retained": {s: retained[s] for s in states if s in retained}, "by_rule": len(by_rule),
                       "retire": [{"state": s, "frozen_utc": manifests[s]["frozen_utc"],
                                   "age_days": round((now - frozen[s]).total_seconds() / 86400, 2), "bytes": facts["bytes"][s],
                                   "files": len(facts["files"][s]), "manifest_sha256": sha256_file(store.release_dir(s) / "CSD_RELEASE.json"),
                                   "proof": proofs[s]} for s in retire_states],
                       "retire_bytes": sum(facts["bytes"][s] for s in retire_states),
                       "blocked": blocked_states, "blocked_by_reason": _count_reasons(blocked_states.values())},
            "segments": {"compacted_inputs": len(facts["compacted_inputs"]),
                         "compacted_inputs_bytes": sum(int(segs[g]["bytes"]) for g in facts["compacted_inputs"] if g in segs),
                         "retire": seg_candidates, "retire_bytes": sum(c["bytes"] for c in seg_candidates),
                         "kept_by_reason": by_reason,
                         "never_candidates": {"staging_not_compacted": sum(1 for g, h in segs.items() if h["cluster"] == "mixed"
                                                                            and g not in facts["compacted_inputs"] and store.available(g)),
                                              "cluster_pure_live": sum(1 for h in segs.values() if h["cluster"] != "mixed")}}}


def _count_reasons(items: Iterable[str]) -> dict[str, int]:
    out: dict[str, int] = {}
    for why in items:
        k = why.split(":")[0]
        out[k] = out.get(k, 0) + 1
    return out


def plan(store: Store | Path | str, *, retain_days: int, keep_last: int, backup_root: Path | str | None = None,
         index_path: Path | str | None = None, require_preservation: bool = True, protected: Mapping[str, str] | None = None,
         now: _dt.datetime | None = None, deep: bool = False, facts: dict[str, Any] | None = None) -> dict[str, Any]:
    """The exact list: which states and segments the rule retires, their bytes, the reason and the proof of recoverability of each,
    and everything that is kept with its reason. READ-ONLY: no lock, nothing written, the share not touched."""
    store = store if isinstance(store, Store) else Store(store)
    facts = facts or gather(store, index_path=index_path, protected=protected, backup_root=backup_root, require_preservation=require_preservation)
    ev = evaluate(facts, retain_days=retain_days, keep_last=keep_last, now=now, deep=deep)
    ref = facts["ref"]
    body = {"states": [r["state"] for r in ev["states"]["retire"]], "segments": [c["segment"] for c in ev["segments"]["retire"]],
            "rule": {k: ev["rule"][k] for k in ("retain_days", "keep_last")}}
    return {"schema": SCHEMA, "generated_utc": utc_now(), "store": str(store.root), "read_only": True,
            "rule_status": "THE OPERATOR'S: no default period exists; a rule is a recorded decision (CONTRACT 6.1, 14 point 2)",
            "reference_copy": ({k: v for k, v in ref["copy"].items() if k != "record"} if ref["copy"] else None),
            "reference_copy_rejected": ref["rejected"], "share_checked": False, "preservation_basis": ref["preservation_basis"],
            "plan_sha256": sha256_bytes(canonical(body).encode("utf-8")), **ev,
            "protection_copies": {
                "BACKUP": "untouched; the lasting copy keeps the retired states (CPD-0089), and so do dated copies made before the retirement; "
                          "later dated copies no longer carry them; retired segments lie under retired/ as before",
                "PRESERVATION": "untouched (the share is not read or written); it rotates like the BACKUP copy it was made from",
                "archive": "retired states move to an archive directory on the workspace volume (never deleted); once the copies made before "
                           "have rotated out it is the only copy of them: its protection and any later deletion are the operator's decisions"}}


def effects(store: Store | Path | str, *, backup_root: Path | str | None = None, index_path: Path | str | None = None,
            keep_last: int, days: Iterable[int] = (*EXTRA_SCENARIO_DAYS, *SCENARIO_DAYS), require_preservation: bool = True,
            protected: Mapping[str, str] | None = None, now: _dt.datetime | None = None,
            facts: dict[str, Any] | None = None) -> dict[str, Any]:
    """What each period WOULD do (the operator chooses; nothing here is a default): per ``retain_days`` the states and segments the
    rule makes candidates ``potential`` (once a complete, verified, preserved copy holds everything) and ``now`` (with the proof the
    copies give today). 7, 30 and 90 days are the ones asked for; 1, 2 and 3 only show the mechanism on a young store."""
    store = store if isinstance(store, Store) else Store(store)
    facts = facts or gather(store, index_path=index_path, protected=protected, backup_root=backup_root, require_preservation=require_preservation)
    rows = {}
    for d in sorted(set(days)):
        pot = evaluate(facts, retain_days=d, keep_last=keep_last, now=now, assume_protected=True)
        act = evaluate(facts, retain_days=d, keep_last=keep_last, now=now)
        rows[str(d)] = {
            "states_by_rule": pot["states"]["by_rule"], "states_bytes_potential": pot["states"]["retire_bytes"],
            "segments_potential": len(pot["segments"]["retire"]), "segments_bytes_potential": pot["segments"]["retire_bytes"],
            "states_now": len(act["states"]["retire"]), "states_bytes_now": act["states"]["retire_bytes"],
            "segments_now": len(act["segments"]["retire"]), "segments_bytes_now": act["segments"]["retire_bytes"],
            "kept_segments_by_reason_potential": pot["segments"]["kept_by_reason"]}
    return {"keep_last": keep_last, "asked_for": list(SCENARIO_DAYS), "informative_only": list(EXTRA_SCENARIO_DAYS), "by_retain_days": rows,
            "note": "potential = what the rule allows once a complete, verified and preserved copy holds the states and compacted segments; "
                    "now = with the proof today's copies give"}


# --- decision, journal, archive ------------------------------------------------------------------------------------------------------


def load_decision(path: Path | str, *, retain_days: int, keep_last: int, archive_root: Path | str | None = None) -> dict[str, Any]:
    """The operator's recorded decision (JSON; ``schema``, ``id``, ``by``, ``at``, ``retention_rule`` {retain_days, keep_last},
    ``scope`` a non-empty subset of ``states``/``segments``, optionally ``archive_root``). Refused unless it names exactly the rule
    this call executes."""
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise RetentionRefused(f"no readable decision record at {path}: {error}") from None
    problems = []
    if not isinstance(data, dict) or data.get("schema") != DECISION_SCHEMA:
        problems.append(f"schema is not {DECISION_SCHEMA}")
    else:
        for key in ("id", "by", "at"):
            if not str(data.get(key) or "").strip():
                problems.append(f"{key} is empty")
        rule = data.get("retention_rule") or {}
        if rule.get("retain_days") != int(retain_days) or rule.get("keep_last") != int(keep_last):
            problems.append(f"the decision names the rule {rule!r}, this run executes retain_days={retain_days}, keep_last={keep_last}")
        scope = data.get("scope")
        if not isinstance(scope, list) or not scope or not set(scope) <= set(SCOPES):
            problems.append(f"scope must be a non-empty subset of {list(SCOPES)}")
        if archive_root is not None and data.get("archive_root") and os.path.normcase(os.path.abspath(data["archive_root"])) != \
                os.path.normcase(os.path.abspath(archive_root)):
            problems.append("the decision names another archive_root")
    if problems:
        raise RetentionRefused("the decision record is not valid for this run: " + "; ".join(problems))
    data["_sha256"] = sha256_file(path)
    return data


def journal(store: Store | Path | str) -> list[dict[str, Any]]:
    root = store.root if isinstance(store, Store) else Path(store)
    path = root / JOURNAL
    if not path.is_file():
        return []
    with open(path, "r", encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def _journal_append(store: Store, event: dict[str, Any]) -> None:
    with open(store.root / JOURNAL, "a", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps({"at": utc_now(), **event}, sort_keys=True) + "\n")
        handle.flush()
        os.fsync(handle.fileno())


def _check_archive(store: Store, archive_root: Path | str) -> Path:
    archive = Path(archive_root)
    here, there = os.path.normcase(os.path.abspath(store.root)), os.path.normcase(os.path.abspath(archive))
    if there == here or there.startswith(here.rstrip("\\/") + os.sep):
        raise RetentionRefused("the archive lies inside the store: the daily copy would still carry the retired states")
    if not archive.is_dir():
        raise RetentionRefused(f"the archive {archive} does not exist (create it first: a retirement never makes a root)")
    if os.stat(archive).st_dev != os.stat(store.root).st_dev:
        raise RetentionRefused("the archive is on another volume: a retirement is an atomic rename; a cross-volume move is a different step")
    return archive


def _hash_files(d: Path) -> dict[str, dict[str, Any]]:
    return {e.name: {"sha256": sha256_file(e.path), "bytes": e.stat().st_size} for e in sorted(os.scandir(d), key=lambda e: e.name) if e.is_file()}


def reconcile(store: Store, archive: Path) -> list[dict[str, Any]]:
    """After a stop inside a move: a ``BEGUN`` without an outcome is settled from what the disk shows. Moved: recorded as retired.
    Not moved: recorded as aborted. Both places hold it: reported and left for a person (never overwritten)."""
    settled, begun = [], {}
    for event in journal(store):
        if event["event"] == "STATE_RETIRE_BEGUN":
            begun[event["state"]] = event
        elif event["event"] in ("STATE_RETIRED", "STATE_RETIRE_ABORTED", "STATE_RESTORED"):
            begun.pop(event["state"], None)
    for state, event in begun.items():
        in_store, in_archive = store.release_dir(state).is_dir(), (archive / state).is_dir()
        if in_store and not in_archive:
            _journal_append(store, {"event": "STATE_RETIRE_ABORTED", "state": state, "why": "the move did not happen (a stop before it)"})
            settled.append({"state": state, "settled": "ABORTED"})
        elif in_archive and not in_store:
            _journal_append(store, {"event": "STATE_RETIRED", "state": state, "archive": str(archive / state), "files": _hash_files(archive / state),
                                    "decision": event.get("decision"), "completed_by": "reconcile (the move was done, its record was not)"})
            settled.append({"state": state, "settled": "RETIRED"})
        else:
            settled.append({"state": state, "settled": "UNRESOLVED", "why": "in both places or in neither: left as it is"})
    return settled


def execute(store_root: Path | str, *, decision_file: Path | str, archive_root: Path | str, backup_root: Path | str,
            index_path: Path | str | None, retain_days: int, keep_last: int, by: str, max_seconds: float = 600.0,
            reviewed_plan: Mapping[str, Any] | None = None, require_preservation: bool = True, now: _dt.datetime | None = None,
            protected: Mapping[str, str] | None = None, clock: Callable[[], float] = time.monotonic,
            _stop_after_begun: str | None = None) -> dict[str, Any]:
    """The guarded execution. Refused (nothing touched) without a decision record that names this very rule. Takes the store's
    writer lock without waiting (``BLOCKED_LOCK`` when it is held: no hold, no status; the next window tries again), re-evaluates
    the rule on the store as it is NOW with the deep proof (SHA-256 of both sides), restricts itself to the reviewed plan when one
    is given, and stops at ``max_seconds`` (``PARTIAL``; the next run continues). States first (oldest first), then segments (after
    the states are gone the segments they alone bound are unbound). Outcomes: ``DONE``, ``NOTHING_TO_DO``, ``PARTIAL``,
    ``BLOCKED_LOCK``, ``REFUSED``."""
    started = clock()
    store = Store(store_root)
    result: dict[str, Any] = {"event": "retention", "at": utc_now(), "outcome": None, "rule": {"retain_days": retain_days, "keep_last": keep_last}}
    try:
        decision = load_decision(decision_file, retain_days=retain_days, keep_last=keep_last, archive_root=archive_root)
        archive = _check_archive(store, archive_root)
    except RetentionRefused as error:
        return {**result, "outcome": "REFUSED", "blocker": str(error)}
    result["decision"] = {k: decision[k] for k in ("id", "by", "at", "scope", "_sha256")}
    only_states = {s for s in (reviewed_plan or {}).get("states", [])} if reviewed_plan is not None else None
    only_segs = {s for s in (reviewed_plan or {}).get("segments", [])} if reviewed_plan is not None else None
    with ExitStack() as stack:
        try:
            stack.enter_context(store.writer("csd retention"))
        except StoreError as error:
            if "another writer holds the store" in str(error):
                return {**result, "outcome": "BLOCKED_LOCK", "blocker": str(error)[:300]}
            raise
        result["reconciled"] = reconcile(store, archive)
        try:
            facts = gather(store, index_path=index_path, protected=protected, backup_root=backup_root, require_preservation=require_preservation)
        except lifecycle.LifecycleRefused as error:            # the release dependencies are unknown: nothing is taken out
            return {**result, "outcome": "REFUSED", "blocker": str(error)}
        ev = evaluate(facts, retain_days=retain_days, keep_last=keep_last, now=now, deep=True, only_states=only_states)
        result["reference_copy"] = ({k: v for k, v in facts["ref"]["copy"].items() if k != "record"} if facts["ref"]["copy"] else None)
        retired_states, partial = [], False
        if "states" in decision["scope"]:
            for item in sorted(ev["states"]["retire"], key=lambda r: r["frozen_utc"]):
                if clock() - started > max_seconds:
                    partial = True
                    break
                s = item["state"]
                src, dst = store.release_dir(s), archive / s
                if dst.exists():
                    result.setdefault("skipped", []).append({"state": s, "why": "the archive already holds a directory of this name"})
                    continue
                files = _hash_files(src)
                _journal_append(store, {"event": "STATE_RETIRE_BEGUN", "state": s, "decision": decision["id"], "archive": str(dst)})
                if _stop_after_begun == s:                    # test hook: a stop between the record and the move
                    raise KeyboardInterrupt("stopped inside the move (test)")
                os.replace(src, dst)
                _journal_append(store, {"event": "STATE_RETIRED", "state": s, "decision": decision["id"], "decision_sha256": decision["_sha256"],
                                        "rule": result["rule"], "by": by, "archive": str(dst), "files": files, "manifest_sha256": item["manifest_sha256"],
                                        "frozen_utc": item["frozen_utc"], "bytes": item["bytes"], "proof": item["proof"]})
                retired_states.append(s)
        result["states_retired"] = retired_states
        retired_segments: list[str] = []
        if "segments" in decision["scope"] and not partial:
            store.refresh()
            facts = gather(store, index_path=index_path, protected=protected, backup_root=backup_root, require_preservation=require_preservation)
            ev = evaluate(facts, retain_days=retain_days, keep_last=keep_last, now=now, deep=True, only_states=only_states, only_segments=only_segs,
                          cascade=False)
            todo = [c["segment"] for c in ev["segments"]["retire"]]
            for i in range(0, len(todo), SEGMENT_BATCH):
                if clock() - started > max_seconds:
                    partial = True
                    break
                batch = todo[i:i + SEGMENT_BATCH]
                store.retire(batch, decision=decision["id"], actor=by)     # the contract's own guard: another available location, or refused
                retired_segments += batch
            if retired_segments:
                _journal_append(store, {"event": "SEGMENTS_RETIRED", "decision": decision["id"], "decision_sha256": decision["_sha256"],
                                        "rule": result["rule"], "by": by, "count": len(retired_segments),
                                        "bytes": sum(int(facts["segments"][g]["bytes"]) for g in retired_segments)})
        result["segments_retired"] = retired_segments
        result["outcome"] = "PARTIAL" if partial else ("DONE" if retired_states or retired_segments else "NOTHING_TO_DO")
        result["seconds"] = round(clock() - started, 3)
    return result


def restore_state(store_root: Path | str, archive_root: Path | str, state: str, *, by: str) -> dict[str, Any]:
    """Bring a retired state back: only if the archive holds exactly the files the journal recorded (SHA-256), under the writer lock;
    the restored state must pass ``check_release``. Recorded as ``STATE_RESTORED``."""
    from . import release as R

    store = Store(store_root)
    archive = Path(archive_root)
    with store.writer("csd retention restore"):
        recorded = [e for e in journal(store) if e["event"] == "STATE_RETIRED" and e["state"] == state]
        if not recorded:
            raise RetentionRefused(f"{state}: the journal records no retirement of it")
        if store.release_dir(state).exists():
            raise RetentionRefused(f"{state}: the store already holds a directory of this name")
        src = archive / state
        if not src.is_dir():
            raise RetentionRefused(f"{state}: not in the archive {archive}")
        now_files = _hash_files(src)
        if now_files != recorded[-1]["files"]:
            raise RetentionRefused(f"{state}: the archive's files are not the ones the journal recorded; not restored")
        os.replace(src, store.release_dir(state))
        problems = R.check_release(store, state)
        _journal_append(store, {"event": "STATE_RESTORED", "state": state, "by": by, "check_release": problems or "ok"})
        return {"state": state, "restored": not problems, "problems": problems}


__all__ = ["plan", "effects", "evaluate", "gather", "execute", "restore_state", "load_decision", "journal", "reconcile", "reference_copy",
           "preserved_copies", "state_proof", "recovery_states", "RetentionRefused", "SCHEMA", "DECISION_SCHEMA", "JOURNAL",
           "SCENARIO_DAYS", "EXTRA_SCENARIO_DAYS"]
