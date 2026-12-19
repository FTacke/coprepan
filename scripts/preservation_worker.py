"""The preservation worker's command line (prepared 2026-12-19, NOT scheduled, NOT activated).

The worker preserves the packs an intake controller (``intake-controller/6``) has sealed and handed over: it promotes pack and index to the
PRESERVATION root, re-reads both masters past the client cache, and writes one receipt per pack. It never writes the ledger, never takes the
workspace writer lock, and never touches a publisher. The controller applies the receipts. See ``docs/intake/preservation_async_design_2026-12-19.md``.

``status``  what the worker has in front of it and did last; local reads only, no contact with the share.
``step``    one bounded step now (at most ``--max-packs`` packs and ``--max-seconds``); stops at the first gate that holds.
``run``     the worker process: bounded steps until the STOP file appears, ``--idle-exit-seconds`` without work, or ``--max-seconds``.
``stop``    ask a running worker to end after the pack it is on (``--clear`` removes the request so that a worker may start again).

Every transfer waits for the same gates the controller's inline path used: the share's back-off after a failed contact, CO.RA.PAN's fresh
observation (degraded, slow, recovering), CO.RA.PAN's quiet windows, the operator's PAUSE_IO file, and the RUNTIME free-space floor. While a
gate holds, the pending packs are spooled without any contact (as before). Budgets are the resource policy's (``catch_up_packs_per_hour``,
``cache_warm_reads_per_hour``), counted in the worker's own status file. One worker at a time: a second process is refused at once.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

REPOSITORY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPOSITORY / "src"))
sys.path.insert(0, str(REPOSITORY / "scripts"))


def _setup(repository: Path, loader=None):
    """The environment the controller uses, and the worker's composition of the existing gates."""
    import intake_operator as OP
    from coprepan import canary_driver, preservation_worker as W, resource_policy as R, storage_roots

    environment, roles = (loader or OP.load_environment)(repository)
    policy = environment.resource_policy
    variables = storage_roots.workstation_environment()
    now = lambda: datetime.now(timezone.utc)  # noqa: E731

    def hold() -> str | None:
        return R.transfer_held(environment.preservation_root) or R.free_space_refusal("RUNTIME", environment.workspace.root, policy)

    def throttle() -> int | None:
        limit = R.maintenance_throttle(policy, now(), variables)            # CPD-0051: a slow but usable share gets a small step
        return None if limit is None else limit["packs_per_step"]

    options = dict(now=now, hold=hold, throttle=throttle, packs_per_hour=policy.catch_up_packs_per_hour, warm_reads_per_hour=policy.cache_warm_reads_per_hour,
                   on_failure=lambda reason: R.report_failure(environment.preservation_root, reason),
                   spool_root=environment.spool_root, spool_policy=environment.spool_policy)
    return W, environment, options, canary_driver


def main(argv: list[str] | None = None, *, repository: Path = REPOSITORY, loader=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("status", help="what the worker has in front of it (local reads only)")
    step = commands.add_parser("step", help="one bounded step now")
    step.add_argument("--max-packs", type=int, default=50)
    step.add_argument("--max-seconds", type=float, default=600.0)
    run = commands.add_parser("run", help="the worker process")
    run.add_argument("--max-packs", type=int, default=50, help="per step")
    run.add_argument("--step-max-seconds", type=float, default=600.0)
    run.add_argument("--interval-seconds", type=float, default=30.0)
    run.add_argument("--idle-exit-seconds", type=float, default=None)
    run.add_argument("--max-seconds", type=float, default=None)
    run.add_argument("--pause-seconds", type=float, default=0.0, help="between two packs (one stream, as CO.RA.PAN asks)")
    stop = commands.add_parser("stop", help="ask a running worker to end")
    stop.add_argument("--clear", action="store_true")
    arguments = parser.parse_args(argv)
    W, environment, options, _ = _setup(repository, loader)
    workspace = environment.workspace
    if arguments.command == "status":
        print(json.dumps({"summary": W.summary(workspace), "status": W.read_status(workspace)}, indent=2, ensure_ascii=False, default=str))
        return 0
    if arguments.command == "stop":
        path = W.worker_directory(workspace) / W.STOP_FILE
        if arguments.clear:
            path.unlink(missing_ok=True)
            print("stop request removed")
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("stop\n", encoding="utf-8", newline="\n")
            print("stop requested: the worker ends after the pack it is on")
        return 0
    from coprepan.exclusive import WorkspaceBusy

    try:
        if arguments.command == "step":
            result = W.run_step(workspace, environment.preservation_root, max_packs=arguments.max_packs, max_seconds=arguments.max_seconds, **options)
        else:
            result = W.run_loop(workspace, environment.preservation_root, max_packs=arguments.max_packs, max_seconds=arguments.max_seconds,
                                interval_seconds=arguments.interval_seconds, idle_exit_seconds=arguments.idle_exit_seconds,
                                pause_seconds=arguments.pause_seconds, step_max_seconds=arguments.step_max_seconds, **options)
    except WorkspaceBusy:
        print("another preservation worker holds the lock: refused")
        return 3
    print(json.dumps(result, indent=2, ensure_ascii=False, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
