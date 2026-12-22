"""The persistent local spool in front of the preservation primary, and its backlog (CPD-0051).

Acquisition -> sealed pack in the workspace (RUNTIME, C:) -> verified copy in the SPOOL (D:, another physical device)
-> throttled, gated promotion to the PRESERVATION primary (NEW_FS) -> the spool's copy released only after the master
on the primary was re-read and verified (contract crosscorpus-storage/v1 P5-P8) -> the regular backup of the primary on D:.

Usage:
  python scripts/storage_spool.py status
  python scripts/storage_spool.py spool-pending [--max-packs N]
  python scripts/storage_spool.py verify-spool
  python scripts/storage_spool.py drain [--max-packs N] [--steps K] [--pause-seconds S] [--ignore-windows]

``spool-pending`` never contacts the primary. ``drain`` starts only when the resource policy permits maintenance now
(``maintenance_hold``: PAUSE_IO, calendar, quiet windows, CO.RA.PAN's observation; a slow-but-usable share permits a
throttled step only) and the share gate is open for transfers; it re-checks both before every step. A workspace copy is
never deleted here; the spool deletes only its own copy, after verification on the primary.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

REPOSITORY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPOSITORY / "src"))

from coprepan import canary_driver as D, core_pipeline, local_first, outage_spool, preservation, primary_backup  # noqa: E402
from coprepan import resource_policy as R, storage_roots  # noqa: E402

GIB = 1024 ** 3
# Scenario bound (2026-12-04): the spool on D: holds at most 50 GiB; D: keeps the policy's SPOOL floor free. A pack averages
# 176 KiB (resource policy basis), so 50 GiB is far above any backlog of this corpus; the floor protects CO.RA.PAN's D: use.
SPOOL_MAX_BYTES = 50 * GIB


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _context():
    env = storage_roots.workstation_environment()
    policy = R.load_policy(R.default_policy_path(REPOSITORY))
    runtime = storage_roots.resolve_root("RUNTIME", env=env)
    spool = storage_roots.resolve_root("SPOOL", env=env)
    return env, policy, runtime, spool, core_pipeline.Workspace(runtime)


def _spool_policy(policy: R.ResourcePolicy) -> outage_spool.SpoolPolicy:
    unified = local_first.spool_policy(policy)                    # CPD-0068: with a local_first section the intake, the worker and this tool share one policy
    if unified is not None:
        return unified
    return outage_spool.SpoolPolicy(min_free_bytes=policy.free_space_floor_bytes["SPOOL"], max_spool_bytes=SPOOL_MAX_BYTES)


def _deferred_weekdays(last_run: dict | None) -> int:
    """Consecutive deferred scheduled backup attempts (most recent first) -- the escalation count (CPD-0051)."""
    recent = list(((last_run or {}).get("recent") or []))
    count = 0
    for row in reversed(recent):
        if str(row.get("outcome", "")).startswith("DEFERRED"):
            count += 1
        else:
            break
    return count


def status(arguments) -> int:
    env, policy, runtime, spool, workspace = _context()
    now = _now()
    pending_packs = D.pending_pack_ids(workspace)
    records = outage_spool.pending_records(spool)
    spooled_packs = sorted({r["object_id"] for r in records})
    oldest = records[0]["spooled_at"] if records else None
    advice = R.sibling_advisory(env, now, max_age_seconds=policy.sibling_signal_max_age_seconds)
    hold = R.maintenance_hold(policy, runtime, now, env)
    throttle = R.maintenance_throttle(policy, now, env)
    backup_value = env.get("COPREPAN_BACKUP_ROOT", "").strip()
    backup = None
    if backup_value:
        root = storage_roots.resolve_root("BACKUP", env=env, writable=False)
        backup = primary_backup.backup_health(root, now=now, calendar=policy.calendar, failure_hours=policy.backup["receipt_failure_hours"])
    deferred = _deferred_weekdays((backup or {}).get("last_attempt"))
    limit = (policy.slow_share or {}).get("escalate_after_deferred_weekdays")
    escalation = []
    if limit and deferred >= limit:
        escalation.append(f"the scheduled backup was deferred {deferred} times in a row (limit {limit}): the operator decides")
    not_spooled = sorted(set(pending_packs) - set(spooled_packs))
    if not_spooled:
        escalation.append(f"{len(not_spooled)} pending pack(s) exist in one copy only (workspace): run spool-pending")
    out = {"at": now.isoformat(timespec="seconds"), "spool_root": str(spool), "spool_volume_free_bytes": outage_spool._free_bytes(spool),
           "pending_packs": len(pending_packs), "spooled_packs": len(spooled_packs), "pending_in_workspace_only": len(not_spooled),
           "spool_objects": len(records), "spool_bytes": outage_spool.spooled_bytes(spool), "spool_oldest": oldest,
           "advisory": advice, "maintenance_now": {"held": list(hold) if hold else None, "throttle": throttle},
           "backup": {k: (backup or {}).get(k) for k in ("level", "last_verified_at", "next_scheduled_start")},
           "deferred_backup_attempts_in_a_row": deferred, "escalation": escalation}
    print(json.dumps(out, indent=1, default=str))
    return 0


def spool_pending(arguments) -> int:
    env, policy, runtime, spool, workspace = _context()
    if spool.resolve().drive.upper() == runtime.resolve().drive.upper():
        raise SystemExit(f"the spool ({spool}) is on the workspace's device: it would not be a second copy")
    reason = "deferred: the primary is held by the resource policy (CPD-0051)"
    done, skipped = [], []
    for identifier in D.pending_pack_ids(workspace)[: arguments.max_packs or None]:
        result = core_pipeline.spool_pending_pack(workspace, identifier, spool_root=spool, spool_policy=_spool_policy(policy),
                                                  reason=reason, now=_now())
        (done if result["spooled"] else skipped).append(identifier)
    print(json.dumps({"spooled_or_confirmed": len(done), "skipped": skipped, "spool_objects": len(outage_spool.pending_records(spool)),
                      "spool_bytes": outage_spool.spooled_bytes(spool)}, indent=1))
    return 0


def verify_spool(arguments) -> int:
    env, policy, runtime, spool, workspace = _context()
    bad = []
    records = outage_spool.pending_records(spool)
    for record in records:
        path = spool / record["spool_relative_path"]
        actual = preservation.sha256_file(path) if path.is_file() else None
        if actual is None or actual[0] != record["sha256"] or actual[1] != record["size_bytes"]:
            bad.append(record["object_id"] + ":" + record["area"])
    print(json.dumps({"objects": len(records), "verified": len(records) - len(bad), "failed": bad}, indent=1))
    return 1 if bad else 0


def drain_hold(policy, runtime, now, env, root, *, ignore_windows: bool = False) -> str | None:
    """Why a drain step must not start now, or ``None``. ``ignore_windows`` is the operator's explicit order to run outside the calendar
    and CO.RA.PAN's quiet windows only: the pause file and CO.RA.PAN's observation (degraded, slow, recovering) and the share gate still hold."""
    hold = R.maintenance_hold(policy, runtime, now, env, calendar=not ignore_windows)
    return hold[1] if hold else R.transfer_held(root)


def drain(arguments) -> int:
    env, policy, runtime, spool, workspace = _context()
    gate = R.ShareGate(runtime, policy, env=env)
    root = gate.guard(lambda: storage_roots.resolve_root("PRESERVATION", env=env), transfer=True)
    steps = []
    held = R.transfer_held(root)
    if not held and outage_spool.pending_records(spool):
        # 2026-12-04: a promotion without the target's manifest cache reads every manifest of the area on the share per object.
        # The drain runs only with the cache (filled from the verified backup: preservation_backup.py seed-cache).
        if core_pipeline.content_index(workspace, root()) is None:
            raise SystemExit("the target's manifest cache cannot be named (no identity marker): no drain")
    for step in range(arguments.steps):
        now = _now()
        held = drain_hold(policy, runtime, now, env, root, ignore_windows=getattr(arguments, "ignore_windows", False))
        if held:
            steps.append({"step": step, "held": held})
            break
        if not outage_spool.pending_records(spool):
            break
        throttle = R.maintenance_throttle(policy, now, env)
        packs = arguments.max_packs
        if throttle is not None:
            packs = min(packs, throttle["packs_per_step"])
        started = time.monotonic()
        report = core_pipeline.drain_spooled_packs(workspace, spool_root=spool, preservation_root=root, now=now, limit=2 * packs)
        actions = {}
        for row in report["drained"]:
            actions[row["action"]] = actions.get(row["action"], 0) + 1
        steps.append({"step": step, "throttle": throttle["mode"] if throttle else "NONE", "objects": actions,
                      "packs_preserved": len(report["packs_preserved"]), "seconds": round(time.monotonic() - started, 1)})
        print(json.dumps(steps[-1]), flush=True)
        if any(r["action"] != outage_spool.DRAIN_PRESERVED for r in report["drained"]):
            break                                                   # target unavailable or a refusal: stop, report
        if step + 1 < arguments.steps:
            time.sleep(arguments.pause_seconds)
    print(json.dumps({"steps": steps, "spool_objects_left": len(outage_spool.pending_records(spool)),
                      "pending_packs_left": len(D.pending_pack_ids(workspace))}, indent=1))
    return 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("status")
    p = sub.add_parser("spool-pending")
    p.add_argument("--max-packs", type=int, default=0)
    sub.add_parser("verify-spool")
    p = sub.add_parser("drain")
    p.add_argument("--max-packs", type=int, default=20)
    p.add_argument("--steps", type=int, default=1)
    p.add_argument("--pause-seconds", type=int, default=60)
    p.add_argument("--ignore-windows", action="store_true",
                   help="the operator's explicit order to drain outside the calendar and the quiet windows (as preservation_backup.py run); "
                        "the pause file, CO.RA.PAN's observation, the share gate and the throttle still hold")
    arguments = parser.parse_args(argv)
    return {"status": status, "spool-pending": spool_pending, "verify-spool": verify_spool, "drain": drain}[arguments.command](arguments)


if __name__ == "__main__":
    sys.exit(main())
