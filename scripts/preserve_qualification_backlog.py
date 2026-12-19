"""Secure the pending packs of the deferred qualification canaries, one receipt after the other (CPD-0036).

A thin, repeatable wrapper around ``canary_driver.preserve_deferred``: it makes **no request to any publisher** and
contacts the preservation share only when every gate of shared storage permits it (operator pause file, weekday
outside CO.RA.PAN's quiet windows, current backup, open share gate). On a Saturday, in a quiet window or under a
closed gate the step ends with ``held_because`` and nothing is touched. What is preserved is not preserved again.

    python scripts/preserve_qualification_backlog.py [--max-packs N] [--receipt-glob GLOB]

It prints one JSON object per receipt and exits 0 only when no pack of any receipt is still pending. The step records
land under ``<RUNTIME>/work/preserve_deferred/`` (resolved from the environment, never a literal path).
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

CHECKOUT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CHECKOUT / "src"))

DEFAULT_GLOB = "docs/canary/evidence/acq1-20261217T*/canary-receipt-*.json"


def select_receipts(checkout: Path, pattern: str = DEFAULT_GLOB) -> list[Path]:
    """The stored canary receipts whose preservation was deferred, oldest first (by name)."""
    chosen = []
    for path in sorted(checkout.glob(pattern)):
        stored = json.loads(path.read_text(encoding="utf-8"))
        if stored.get("preservation") == "deferred_local":
            chosen.append(path)
    return chosen


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--max-packs", type=int, default=None)
    parser.add_argument("--receipt-glob", default=DEFAULT_GLOB)
    arguments = parser.parse_args(argv)

    from coprepan import canary_driver, storage_roots
    from coprepan.canary_driver import format_instant

    environment = storage_roots.workstation_environment()
    runtime = storage_roots.resolve_root("RUNTIME", env=environment)
    out_dir = Path(runtime) / "work" / "preserve_deferred"
    out_dir.mkdir(parents=True, exist_ok=True)
    pending = 0
    for receipt in select_receipts(CHECKOUT, arguments.receipt_glob):
        stored = json.loads(receipt.read_text(encoding="utf-8"))
        now = datetime.now(timezone.utc)
        result = canary_driver.preserve_deferred(stored, environment=environment, now=now, max_packs=arguments.max_packs)
        target = out_dir / f"{stored['run_id']}.{format_instant(now).replace(':', '')}.json"
        target.write_bytes(canary_driver.record_json(result))
        pending += len(result["still_pending"])
        print(json.dumps({"run_id": stored["run_id"], "pending_before": result["pending_before"], "attempted": result["attempted"],
                          "preserved": len(result["preserved"]), "still_pending": len(result["still_pending"]),
                          "held_because": result["held_because"]}))
        if result["held_because"]:
            break  # a gate holds for every receipt alike; do not contact anything further
    return 0 if pending == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
