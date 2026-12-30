"""Incremental, resumable verification of a dated BACKUP copy (decision CPD-0079).

Every dated copy is a new physical copy, so its own evidence and seals start empty. Re-running every frozen state on every copy
costs states x parts and outgrew the time budget. What a copy gets now:

* **always, on this copy:** the release, base and head states (``copying.verification_order``), and every byte of every object any
  claimed state reads, hashed against its name on this copy;
* **on this copy, in this order, within the time budget:** states never verified before, states whose verification inputs changed,
  states a run before left out, states whose last full verification is older than ``reverify_days``, then a small slice of the
  oldest still-current ones, so that they do not all fall due together;
* **carried:** every other state whose verification inputs are identical to those of a passing verification on an earlier dated copy
  that is younger than ``reverify_days``. It gets no seal here (a reader still refuses it until ``verify`` runs on this copy), is
  listed under ``carried`` in the record, never under ``verified``, and keeps the time of the verification it rests on.

The *inputs* of a state's verification (:class:`_Inputs`) are: every file of the state (manifest, spec, types, binding files), the
catalogue of every segment it binds (header hash; the parts table is checked against it), the segment each of those parts is read
from now, the registry's retirement and withdrawal events, and the verifier's version.

A run that does not finish leaves what it verified: the record is written as soon as the required states pass, updated while the
rest runs, and the next run -- tomorrow's copy, or the same day's again -- continues from it. ``verification_complete`` is true
only when every frozen state of the copy is verified here or carried. A state that fails is logged (``state_failed``), the record is
withdrawn, and nothing verified before that failure is carried for it any more.
"""

from __future__ import annotations

import datetime as _dt
import json
import math
import sys
import time
from pathlib import Path
from typing import Any, Callable, Mapping

from .identity import canonical, sha256_bytes, sha256_file
from .store import Store, utc_now

REVERIFY_DAYS_DEFAULT = 30          # a PROPOSAL of CPD-0079: the longest a state is carried without its own full verification
RESERVE_DAYS = 5                    # the slice finishes a cycle this many daily runs early (CPD-0072's reserve)
CHECKPOINT_SECONDS = 60.0
FINGERPRINT = "coprepan-csd-backup-inputs/1"


def _instant(text: Any) -> _dt.datetime | None:
    try:
        moment = _dt.datetime.fromisoformat(str(text).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    return moment if moment.tzinfo else moment.replace(tzinfo=_dt.timezone.utc)


class _Inputs:
    """What the verification of a state reads, on one copy, as a digest. Catalogues are read once per segment."""

    def __init__(self, store: Store):
        from .verify import VERIFIER

        self.store = store
        self.verifier = VERIFIER
        self.available = store.available_segments()
        self.index = store.location_index()
        self.segments: dict[str, tuple[str, list[str]] | None] = {}
        events = [raw.decode("utf-8") for epoch in store.registry_epochs() for raw in epoch
                  if b'"RETIRE"' in raw or b'"WITHDRAW"' in raw]
        self.exclusions = sha256_bytes("\n".join(events).encode("utf-8"))

    def _segment(self, sha: str) -> tuple[str, list[str]] | None:
        if sha not in self.segments:
            try:
                rows = self.store._catalogue_rows(sha, columns=["part_id"])         # a parts table is checked against its header
                read_from = set()
                for r in rows:
                    places = self.index.get(r["part_id"], [])
                    read_from.add(next((s for _q, s, _a, _n in reversed(places) if s in self.available), "-"))
                self.segments[sha] = (str(self.store.header_sha256(sha)), sorted(read_from))
            except Exception:  # noqa: BLE001 -- a catalogue that cannot be read is no carry; the verification names the finding
                self.segments[sha] = None
        return self.segments[sha]

    def of(self, state: str) -> dict[str, Any] | None:
        """``{"fingerprint", "manifest_sha256", "objects"}``, or ``None`` when the state's inputs cannot be established (then it is
        verified, never carried)."""
        import pyarrow.parquet as pq

        d = self.store.release_dir(state)
        try:
            files = {p.name: sha256_file(p) for p in sorted(d.iterdir()) if p.is_file()}
            bound = sorted(set(pq.read_table(d / "SEGMENTS.parquet", columns=["segment"]).column("segment").to_pylist()))
        except Exception:  # noqa: BLE001
            return None
        segments, objects = [], set()
        for sha in bound:
            got = self._segment(sha) if sha in self.store.segments() else None
            if got is None or "-" in got[1]:
                return None
            segments.append([sha, got[0], got[1]])
            objects.update(map(sys.intern, got[1]))              # the states share their objects: one string each
            if sha in self.available:
                objects.add(sys.intern(sha))
        body = {"kind": FINGERPRINT, "verifier": self.verifier, "files": files, "segments": segments, "exclusions": self.exclusions}
        return {"fingerprint": sha256_bytes(canonical(body).encode("utf-8")), "manifest_sha256": files.get("CSD_RELEASE.json"),
                "objects": objects}


def inputs_of(store: Store, states: list[str]) -> dict[str, dict[str, Any] | None]:
    try:
        probe = _Inputs(store)
    except Exception:  # noqa: BLE001 -- a catalogue that cannot be read: nothing is carried, the verification names the finding
        return {s: None for s in states}
    return {s: probe.of(s) for s in states}


def basis(root: Path) -> tuple[dict[str, dict[str, Any]], set[str]]:
    """``({state: the newest passing full verification a record names}, states the newest record left out)``. A state that failed
    a verification after that time (``state_failed`` in the log) has no basis."""
    from . import backup as B

    entries: dict[str, dict[str, Any]] = {}
    left_over: set[str] = set()
    for n, date in enumerate(B.verified_names(root)):
        rec = B.read_record(root / date) or {}
        if n == 0:
            left_over = {x["state"] for x in rec.get("not_verified") or []}
        for state, v in (rec.get("verified") or {}).items():
            if v.get("ok") and v.get("fingerprint") and v.get("verified_utc"):
                entries.setdefault(state, {"fingerprint": v["fingerprint"], "manifest_sha256": v.get("manifest_sha256"),
                                           "verified_utc": v["verified_utc"], "verified_on": date, "copy_id": rec.get("copy_id")})
        for state, c in (rec.get("carried") or {}).items():
            entries.setdefault(state, {k: c.get(k) for k in ("fingerprint", "manifest_sha256", "verified_utc", "verified_on",
                                                             "copy_id")})
    log = root / B.LOG
    if log.is_file():
        with open(log, "r", encoding="utf-8") as handle:
            for raw in handle:
                if '"state_failed"' not in raw:
                    continue
                try:
                    event = json.loads(raw)
                except ValueError:
                    continue
                entry = entries.get(event.get("state"))
                failed_at, verified_at = _instant(event.get("at")), _instant((entry or {}).get("verified_utc"))
                if event.get("event") == "state_failed" and entry and failed_at and verified_at and failed_at >= verified_at:
                    del entries[event["state"]]
    return entries, left_over


def plan(order: list[tuple[str, str]], inputs: Mapping[str, Any], known: Mapping[str, dict[str, Any]], left_over: set[str], *,
         reverify_days: float, now: _dt.datetime) -> dict[str, Any]:
    """Which states this run verifies, in which order, and which it may carry. ``order``: ``copying.verification_order``."""
    required = [s for s, tier in order if tier != "other"]
    others = [s for s, tier in order if tier == "other"]           # newest first
    new, changed, left, overdue, current = [], [], [], [], []
    for state in others:
        entry, mine = known.get(state), inputs.get(state)
        if entry is None:
            (left if state in left_over else new).append(state)
            continue
        at = _instant(entry.get("verified_utc"))
        if mine is None or mine["fingerprint"] != entry.get("fingerprint"):
            changed.append(state)
        elif at is None or (now - at).total_seconds() > reverify_days * 86400:
            overdue.append(state)
        else:
            current.append(state)

    def age_order(state: str) -> tuple[str, str]:
        return str(known[state].get("verified_utc")), state

    overdue.sort(key=age_order)
    share = math.ceil(len(others) / max(reverify_days - RESERVE_DAYS, 1)) if others else 0
    due_soon = [s for s in sorted(current, key=age_order)
                if (now - _instant(known[s]["verified_utc"])).total_seconds() >= 86400][:share]
    return {"required": required, "others": others, "carry": set(current),
            "must": new + changed + list(reversed(left)) + overdue, "slice": due_soon,
            "why": {**{s: "never verified" for s in new}, **{s: "its verification inputs changed" for s in changed},
                    **{s: "left out by the run before" for s in left},
                    **{s: f"last full verification older than {reverify_days:g} days" for s in overdue}},
            "counts": {"new": len(new), "changed": len(changed), "left_over": len(left), "overdue": len(overdue),
                       "current": len(current), "slice": len(due_soon)}}


def verify_copy(root: Path, dated: Path, *, budget_seconds: float | None, reverify_days: float = REVERIFY_DAYS_DEFAULT,
                publish: Callable[[dict[str, Any]], None], retract: Callable[[], None], previous: Mapping[str, Any] | None = None,
                now: _dt.datetime | None = None, lasting: bool = False) -> dict[str, Any]:
    """``lasting``: the copy is supplemented, not new (CPD-0089): what ``previous`` verified on it stands while its inputs are the same
    and it is younger than ``reverify_days``; the oldest are verified again in the daily slice.

    Verify the copy ``dated/store`` as the module says. ``publish(fields)`` writes the verification fields of the record (called
    once the required states pass, then as the run goes on); ``retract()`` withdraws a published record after a failure.
    ``previous``: the record of THIS copy when an earlier run left it incomplete (resume). Returns the run's report; ``ok`` only
    if every required state passed and nothing failed."""
    from . import backup as B
    from . import copying
    from . import verify as V

    started = time.perf_counter()
    now = now or _dt.datetime.now(_dt.timezone.utc)
    store_dir = Path(dated) / B.COPY_DIR
    copy = Store(store_dir)
    order = copying.verification_order(copy)
    tiers = dict(order)
    inputs = inputs_of(Store(store_dir), [s for s, _t in order])
    known, left_over = basis(Path(root))
    todo = plan(order, inputs, known, left_over, reverify_days=reverify_days, now=now)

    here: dict[str, dict[str, Any]] = {}
    sealed_objects: set[str] = set()
    failed: list[str] = []
    stats = {"objects_hashed": 0, "objects_reused": 0, "bytes_hashed": 0}
    published = False
    last_publish = time.perf_counter()

    def take_seal(state: str) -> None:
        try:
            seal = json.loads(V._seal_path(copy, state).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return
        sealed_objects.update(seal.get("objects") or {})

    for state, entry in ((previous or {}).get("verified") or {}).items():          # resume: what this copy already holds
        if lasting and entry.get("ok") and state in tiers:
            at, mine = _instant(entry.get("verified_utc")), inputs.get(state)
            if state in todo["slice"] or mine is None or mine["fingerprint"] != entry.get("fingerprint") or at is None \
                    or (now - at).total_seconds() > reverify_days * 86400:
                continue
        if state in tiers and entry.get("ok"):
            here[state] = dict(entry)
            take_seal(state)

    def carried() -> dict[str, dict[str, Any]]:
        return {s: {**known[s], "tier": tiers[s]} for s in todo["others"] if s in todo["carry"] and s not in here}

    def objects_of_carried() -> set[str]:
        return {o for s in carried() for o in inputs[s]["objects"]}

    def fields() -> dict[str, Any]:
        claimed = carried()
        missing = [{"state": s, "tier": tiers[s], "why": todo["why"].get(s, "not reached")}
                   for s, _t in order if s not in here and s not in claimed]
        unsealed = {}
        for sha in sorted(objects_of_carried() - sealed_objects):
            st = V.object_stat(copy, sha)
            unsealed[sha] = list(st) if st else None
        times = [e["verified_utc"] for e in (*here.values(), *claimed.values()) if e.get("verified_utc")]
        scope = (f"{len(here)} states verified on this copy (sealed), {len(claimed)} carried: inputs identical to a full verification "
                 f"on an earlier copy at most {reverify_days:g} days old, their objects hashed on this copy, no seal here"
                 + (f", {len(missing)} NOT verified (listed)" if missing else ""))
        return {"copy_id": copy.copy_id, "verified": here, "carried": claimed, "unsealed_objects": unsealed,
                "not_verified": missing, "verification_complete": not missing, "verification_scope": scope,
                "reverify_days": reverify_days, "oldest_verification_utc": min(times) if times else None,
                "verification": {"mode": "incremental (CPD-0079): required states and new, changed, left-out and due states on this "
                                         "copy; unchanged states carried; every claimed object hashed on this copy",
                                 "planned": todo["counts"], "verified_here": len(here), "carried": len(claimed), **stats}}

    def publish_now() -> None:
        nonlocal published, last_publish
        publish(fields())
        published, last_publish = True, time.perf_counter()

    def fail(state: str) -> None:
        failed.append(state)
        B._append_log(Path(root), {"event": "state_failed", "state": state, "at": utc_now(), "date": Path(dated).name})
        if published:
            retract()

    def took(state: str, res: dict[str, Any]) -> None:
        fixity = res.get("fixity") or {}
        stats["objects_hashed"] += fixity.get("checked", 0)
        stats["objects_reused"] += fixity.get("reused", 0)
        stats["bytes_hashed"] += fixity.get("bytes_read", 0)
        if not res.get("ok"):
            here.pop(state, None)
            fail(state)
            return
        mine = inputs.get(state) or {}
        here[state] = {"ok": True, "tier": tiers[state], "copy_binding": res.get("copy_binding"), "seconds": res.get("seconds"),
                       "verified_utc": utc_now(), "fingerprint": mine.get("fingerprint"), "manifest_sha256": mine.get("manifest_sha256")}
        take_seal(state)
        if published and not failed and time.perf_counter() - last_publish >= CHECKPOINT_SECONDS:
            publish_now()

    stopped: str | None = None
    first = [s for s in todo["required"] if s not in here]
    if first:
        run = V.verify_states(copy, first, resume=lasting or previous is not None, on_result=took)
        stopped = run["stopped"]
    if not failed and all(s in here for s in todo["required"]):
        bad = V.check_objects(copy, sorted(objects_of_carried()))
        stats["objects_hashed"] += bad["checked"]
        stats["bytes_hashed"] += bad["bytes_read"]
        if bad["failed"]:
            hit = sorted(s for s in carried() if inputs[s]["objects"] & set(bad["failed"]))
            for s in hit:
                fail(s)
        else:
            publish_now()
            rest = [s for s in (*todo["must"], *todo["slice"]) if s not in here]
            if rest:
                left = None if budget_seconds is None else max(budget_seconds - (time.perf_counter() - started), 0)
                run = V.verify_states(copy, rest, max_seconds=left, resume=True, on_result=took)
                stopped = run["stopped"]
            if not failed:
                publish_now()
    final = fields()
    required_ok = all(s in here for s in todo["required"])
    ok = required_ok and not failed
    report_states = {s: {k: e.get(k) for k in ("ok", "tier", "copy_binding", "seconds")} for s, e in here.items()}
    report_states.update({s: {"ok": False, "tier": tiers.get(s)} for s in failed})
    return {"copy_id": copy.copy_id, "verified": report_states, "carried": len(final["carried"]), "failed": failed,
            "not_verified": final["not_verified"], "stopped": stopped, "complete": ok and final["verification_complete"],
            "verification_seconds": round(time.perf_counter() - started, 3), "verification": final["verification"], "ok": ok}


__all__ = ["verify_copy", "plan", "basis", "inputs_of", "REVERIFY_DAYS_DEFAULT", "RESERVE_DAYS", "FINGERPRINT"]
