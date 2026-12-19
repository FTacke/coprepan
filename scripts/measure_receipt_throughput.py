"""Measure how fast the intake controller applies and derives the preservation worker's receipts -- on an isolated copy.

Why: in ``in8-20261219-72h`` the controller applied about 10 receipts per cycle while about 60 packs were made per cycle; the backlog
grew by about 60 packs per cycle. The cost was per pack: the whole ledger (412,000 records) was replayed several times, the identity
and label tables were read again, and the share's identity marker was read twice (``docs/intake/receipt_throughput_2026-12-19.md``).

What it does -- **read-only on the source workspace, every write goes to ``--work-dir``**:

``prepare``  copies the ledger, the identity tables and the admission labels of a workspace (each cut back to its last complete line, as a
             reader of a file the controller is appending to must), copies ``--packs`` of the oldest packs that are pending in that
             ledger (sealed pack, index, manifest), hands them over and lets the real worker (``preservation_worker.run_step``) make their
             receipts against a LOCAL stand-in preservation root. ``--grow N`` appends synthetic, valid, fully preserved subjects until the
             ledger holds N times its records (chain, schema and state machine are the real ones): the workspace of a later wave.
``time``     runs ONE full controller pass (seal, hand over, apply, derive, pending packs) from the code in ``--src`` on that copy and prints
             wall seconds, seconds per pack and what the ledger cache did. Run it once with the baseline checkout's ``src`` and once with this
             one's, on a fresh ``prepare`` each time (a pass changes the copy).
``compare``  does ``prepare`` + ``time`` for a list of growth factors and one or two ``--src`` directories and prints one table.

No request is made, no share is contacted, nothing is written to the source workspace.
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]


def _cut(data: bytes) -> bytes:
    return data[: data.rfind(b"\n") + 1]


def _import(src: Path):
    sys.path.insert(0, str(src))
    from coprepan import canary_driver, core_pipeline, intake, outage_spool, pack, preservation_worker, registry  # noqa: PLC0415

    return canary_driver, core_pipeline, intake, outage_spool, pack, preservation_worker, registry


def grow_ledger(ledger_path: Path, target_records: int, src: Path) -> int:
    sys.path.insert(0, str(src))
    from coprepan.canonical import line_json, sha256_bytes  # noqa: PLC0415
    from coprepan.ledger import PRESERVATION, LedgerRecord  # noqa: PLC0415

    lines = ledger_path.read_bytes().split(b"\n")[:-1]
    last = json.loads(lines[-1])
    seq, chain = last["seq"] + 1, sha256_bytes(lines[-1] + b"\n")
    steps = ["DISCOVERED", "FETCH_PLANNED", "FETCHED", "RAW_VERIFIED", "PRESERVATION_PENDING", "RAW_PRESERVED"]
    out, k = [], 0
    while seq < target_records:
        subject, previous = f"synthetic_pad:fetch:{k:09d}", None
        for state in steps:
            named = state in ("RAW_VERIFIED", "PRESERVATION_PENDING", "RAW_PRESERVED")
            details = {"pack_id": f"pk1-synthetic_pad-20260101-{k // 50:06d}", "pack_sha256": "0" * 64} if named else {}
            line = line_json(LedgerRecord(seq, subject, previous, state, "2026-01-01T00:00:00.000000Z", details, chain).as_row(PRESERVATION.name))
            out.append(line)
            chain, previous, seq = sha256_bytes(line), state, seq + 1
        k += 1
    with open(ledger_path, "ab") as handle:
        handle.write(b"".join(out))
    return seq


def prepare(source: Path, work: Path, packs: int, grow: int, src: Path) -> dict:
    source, work = source.resolve(), work.resolve()
    if work == source or source in work.parents:
        raise SystemExit("--work-dir must not be inside the source workspace")
    shutil.rmtree(work, ignore_errors=True)
    ws = work / "ws"
    for name in ("ledgers", "identity", "admission", "packs"):
        (ws / name).mkdir(parents=True)
    (ws / "ledgers" / "preservation.jsonl").write_bytes(_cut((source / "ledgers" / "preservation.jsonl").read_bytes()))
    for table in ("documents", "observations", "relations", "versions"):
        if (source / "identity" / f"{table}.jsonl").exists():
            (ws / "identity" / f"{table}.jsonl").write_bytes(_cut((source / "identity" / f"{table}.jsonl").read_bytes()))
    if (source / "admission" / "labels.jsonl").exists():
        (ws / "admission" / "labels.jsonl").write_bytes(_cut((source / "admission" / "labels.jsonl").read_bytes()))
    canary_driver, core_pipeline, _intake, outage_spool, _pack, worker, _registry = _import(src)
    workspace = core_pipeline.Workspace(ws)
    ledger = workspace.ledger()
    pending = sorted({p for p in ledger.tracked().values() if p}, key=worker._age_key)
    chosen = [p for p in pending if (source / "packs" / f"{p}.warc.gz").exists()][:packs]
    for p in chosen:
        for suffix in (".warc.gz", ".index.jsonl", ".pack.json"):
            shutil.copy2(source / "packs" / f"{p}{suffix}", ws / "packs" / f"{p}{suffix}")
    now = datetime.now(timezone.utc)
    worker.reconcile(workspace, chosen, now=now)
    root = work / "root"
    root.mkdir()
    result = worker.run_step(workspace, lambda: root, now=lambda: now, max_packs=len(chosen) or 1, hold=lambda: None, spool_root=lambda: work / "spool",
                             spool_policy=outage_spool.SpoolPolicy(min_free_bytes=1, max_spool_bytes=1 << 30))
    records = len(ledger)
    if grow > 1:
        records = grow_ledger(ws / "ledgers" / "preservation.jsonl", len(ledger) * grow, src)
    (work / "chosen.json").write_text(json.dumps(chosen), encoding="utf-8")
    return {"packs": len(chosen), "receipted": len(result["receipted"]), "ledger_records": records}


def timed_pass(work: Path, src: Path) -> dict:
    canary_driver, core_pipeline, intake, _spool, pack, _worker, registry = _import(src)
    workspace = core_pipeline.Workspace(work / "ws")
    root = work / "root"
    env = intake.Environment(workspace=workspace, registry=registry.load_registry(src.parent / "config" / "outlet_registry.json"), policy={},
                             identity=None, schedule_policy=None, candidate_rules={}, preservation_root=lambda: root, spool_root=None, spool_policy=None,
                             clock=lambda: datetime.now(timezone.utc), read_root=lambda: root, worker_alive=lambda: True)
    chosen = json.loads((work / "chosen.json").read_text(encoding="utf-8"))
    state = {"derive_backlog": []}
    began = time.perf_counter()
    waiting = intake._worker_pass(env, state, sorted({pack.pack_outlet(c) for c in chosen}))
    elapsed = time.perf_counter() - began
    first = dict(state["worker_pass"])                       # the first pass's own summary: the second one overwrites it
    began = time.perf_counter()
    intake._worker_pass(env, state, sorted({pack.pack_outlet(c) for c in chosen}))
    idle = time.perf_counter() - began
    cache = getattr(env, "ledger_cache", None)
    return {"src": str(src), "packs": len(chosen), "pass_seconds": round(elapsed, 2), "seconds_per_pack": round(elapsed / max(1, len(chosen)), 3),
            "idle_pass_seconds": round(idle, 2), "applied": first["applied"], "backlog_left": len(waiting),
            "derive_backlog": len(state.get("derive_backlog") or []), "ledger_replays": getattr(cache, "replays", None)}


def _working_set() -> tuple[int, int]:
    """``(working set, peak working set)`` of this process in bytes (Windows psapi; resource on POSIX)."""
    import ctypes
    import os

    if os.name != "nt":
        import resource

        peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024
        return peak, peak
    from ctypes import wintypes

    class Counters(ctypes.Structure):
        _fields_ = [("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD), ("PeakWorkingSetSize", ctypes.c_size_t), ("WorkingSetSize", ctypes.c_size_t),
                    ("QuotaPeakPagedPoolUsage", ctypes.c_size_t), ("QuotaPagedPoolUsage", ctypes.c_size_t), ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                    ("QuotaNonPagedPoolUsage", ctypes.c_size_t), ("PagefileUsage", ctypes.c_size_t), ("PeakPagefileUsage", ctypes.c_size_t)]

    counters = Counters()
    counters.cb = ctypes.sizeof(counters)
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    psapi = ctypes.WinDLL("psapi", use_last_error=True)
    kernel32.GetCurrentProcess.restype = wintypes.HANDLE
    psapi.GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.POINTER(Counters), wintypes.DWORD]
    psapi.GetProcessMemoryInfo.restype = wintypes.BOOL
    if not psapi.GetProcessMemoryInfo(kernel32.GetCurrentProcess(), ctypes.byref(counters), counters.cb):
        raise OSError(ctypes.get_last_error(), "GetProcessMemoryInfo failed")
    return counters.WorkingSetSize, counters.PeakWorkingSetSize


def memory_of_the_ledger_view(ledger_path: Path, src: Path) -> dict:
    """What the writer's ledger view costs in memory: working set before and after the cache's first ``get`` (the one replay), after a
    refresh over 1,000 appended records, and the peak. One process, one ledger: run it once per size."""
    sys.path.insert(0, str(src))
    from coprepan import core_pipeline  # noqa: PLC0415

    before, _ = _working_set()
    workspace = core_pipeline.Workspace(ledger_path.parent.parent)
    cache = core_pipeline.LedgerCache(workspace)
    ledger = cache.get()
    after, peak = _working_set()
    return {"ledger_file_mib": round(ledger_path.stat().st_size / 2**20, 1), "records": len(ledger), "subjects": len(ledger.states()),
            "working_set_before_mib": round(before / 2**20, 1), "working_set_after_mib": round(after / 2**20, 1), "peak_working_set_mib": round(peak / 2**20, 1),
            "view_cost_mib": round((after - before) / 2**20, 1), "replays": cache.replays}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = parser.add_subparsers(dest="command", required=True)
    memory = sub.add_parser("memory", help="the working set of the writer's ledger view for one ledger file")
    memory.add_argument("--ledger", type=Path, required=True, help="<workspace>/ledgers/preservation.jsonl (read only)")
    memory.add_argument("--src", type=Path, default=REPO / "src")
    for name in ("prepare", "time", "compare"):
        p = sub.add_parser(name)
        p.add_argument("--work-dir", type=Path, required=True)
        p.add_argument("--src", type=Path, default=REPO / "src", help="the src directory to import coprepan from")
        if name != "time":
            p.add_argument("--source-workspace", type=Path, required=True, help="read-only")
            p.add_argument("--packs", type=int, default=24)
        if name == "prepare":
            p.add_argument("--grow", type=int, default=1, help="multiply the ledger's records by this (synthetic, valid)")
        if name == "compare":
            p.add_argument("--grow", type=int, nargs="+", default=[1, 2, 4])
            p.add_argument("--baseline-src", type=Path, help="the src of the checkout to compare with (read only)")
    args = parser.parse_args()
    if args.command == "memory":
        print(json.dumps(memory_of_the_ledger_view(args.ledger, args.src), indent=1))
    elif args.command == "prepare":
        print(json.dumps(prepare(args.source_workspace, args.work_dir, args.packs, args.grow, args.src), indent=1))
    elif args.command == "time":
        print(json.dumps(timed_pass(args.work_dir, args.src), indent=1))
    else:
        rows = []
        for factor in args.grow:
            for label, src in (("baseline", args.baseline_src), ("candidate", args.src)):
                if src is None:
                    continue
                made = subprocess.run([sys.executable, __file__, "prepare", "--work-dir", str(args.work_dir), "--source-workspace", str(args.source_workspace),
                                       "--packs", str(args.packs), "--grow", str(factor), "--src", str(args.src)], capture_output=True, text=True, check=True)
                timed = subprocess.run([sys.executable, __file__, "time", "--work-dir", str(args.work_dir), "--src", str(src)], capture_output=True, text=True, check=True)
                rows.append({"variant": label, "ledger_factor": factor, **json.loads(made.stdout), **json.loads(timed.stdout)})
        print(json.dumps(rows, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
