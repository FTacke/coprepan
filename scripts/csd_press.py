"""CO.PRE.PAN scientific dataset (CSD): build working states from the native layer objects, and qualify them.

    python scripts/csd_press.py build --runtime <workspace> --ledger <pinned ledger copy> --store <dir> --workdir <dir>
                                      --state <id> [--previous <id>] [--staging] [--cut-lines N] [--limit N]
    python scripts/csd_press.py verify --store <dir> --state <id> [--full]
    python scripts/csd_press.py equivalence --store <dir> --state <id> --bundle <analysis bundle dir> [--record]
    python scripts/csd_press.py refreeze --store <dir> --state <id> --as <new id>
    python scripts/csd_press.py freeze --store <dir> --from-state <id> --release-id <id> --decision-id <id> --by <name> [--at <iso>]
                                       [--members <file>]
    python scripts/csd_press.py restate-status --store <dir> --index <work index> --state <new id> --layer <l> [--layer <l>]
                                               --status <STATUS> --decision <decision ref>
    python scripts/csd_press.py restate-versions --store <dir> --index <work index> --state <new id> --layer <l> [--layer <l>]
                                                 --decision <decision ref>
    python scripts/csd_press.py sizes --store <dir>
    python scripts/csd_press.py releases [--backup-root <backup role>/csd] [--json]
    python scripts/csd_press.py package --release <id> [--backup-root <backup role>/csd] --out <new dir>
    python scripts/csd_press.py package --store <dir> --state <id> --out <new dir> [--include-corpus-scoped]
    python scripts/csd_press.py backup --store <dir> --to-root <backup role>/csd --lasting [--reread-seconds N | --reread-all]
    python scripts/csd_press.py backup --store <dir> --to-root <backup role>/csd [--keep N]    (a dated full copy; only before the lasting one)
    python scripts/csd_press.py backup-retention --backup-root <backup role>/csd --keep-daily 14 --keep-weekly 8
                                                 [--today <date>] [--assume-daily-until <date>] [--carry-days 30]
    python scripts/csd_press.py preserve --backup-root <backup role>/csd --to-root <PRESERVATION>/csd --lasting
    python scripts/csd_press.py preserve-status --backup-root <backup role>/csd [--to-root <PRESERVATION>/csd --check-share]
    python scripts/csd_press.py retention-plan --store <dir> --backup-root <backup role>/csd --retain-days N --keep-last N
                                               [--index <work index>] [--deep] [--out f]
    python scripts/csd_press.py retention-execute --store <dir> --index <work index> --backup-root <backup role>/csd
                                               --archive-root <dir outside the store> --decision <record>
                                               --retain-days N --keep-last N --by <name> [--plan f] [--max-minutes M]
    python scripts/csd_press.py retention-restore --store <dir> --archive-root <dir> --state <id> --by <name>
    python scripts/csd_press.py backup-coverage --backup-root <backup role>/csd [--against <date>] [--deep] [--out f]

``backup-retention`` is the READ-ONLY dry run of the backup's retention (CPD-0087): every dated copy, kept or removed, with why and
its bytes; with --today/--assume-daily-until as a forecast on hypothetical future copies.

``retention-plan`` and ``backup-coverage`` are READ-ONLY (no default retention period exists: both numbers are required);
``retention-execute`` needs a recorded operator decision naming the rule. Exit codes: 0 done/covered, 1 failed, 3 refused/partial/not covered.

``preserve`` is the local-first step: the newest VERIFIED backup copy is transferred to PRESERVATION (copy-store of the copy, own
copy id, own verification) instead of building a second copy from the working store; ``preserve-status`` shows the pending
protection job and the backlog. Exit codes: 0 done, 1 failed, 3 blocked/held (a person or the next window may act).

Development tooling of a NOT ADOPTED contract (crosscorpus-scientific-dataset/v1, draft revision 3): it writes only below --store and
--workdir, reads the workspace and the bundle, never writes them, and freezes ``working_state`` only. Needs the CANDIDATE pins
(pyarrow, duckdb).
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from coprepan.csd import press_build, verify  # noqa: E402
from coprepan.csd.store import Store, StoreError  # noqa: E402


def cut_ledger(ledger: Path, lines: int, workdir: Path) -> Path:
    """The ledger as it stood after its first ``lines`` lines (it is append-only), written once into the work directory."""
    out = workdir / f"ledger_cut_{lines}.jsonl"
    if out.exists():
        return out
    workdir.mkdir(parents=True, exist_ok=True)
    with open(ledger, "rb") as src, open(out, "xb") as dst:
        for i, line in enumerate(src, 1):
            if i > lines:
                break
            dst.write(line)
    return out


def _default_backup_root() -> Path:
    """``csd_backup`` beside the BACKUP root of this checkout's workstation ``.env`` (where the backup task writes)."""
    from coprepan import storage_roots

    env = storage_roots.workstation_environment(Path(__file__).resolve().parents[1])
    return storage_roots.resolve_root("BACKUP", env=env, writable=False).parent / "csd_backup"


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--log", type=Path, default=None,
                        help="under the windowless interpreter of a scheduled task (no stdout): append output and errors here")
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("build")
    p.add_argument("--runtime", type=Path, required=True)
    p.add_argument("--ledger", type=Path, required=True)
    p.add_argument("--store", type=Path, required=True)
    p.add_argument("--workdir", type=Path, required=True)
    p.add_argument("--state", required=True)
    p.add_argument("--previous", default=None)
    p.add_argument("--staging", action="store_true")
    p.add_argument("--cut-lines", type=int, default=None)
    p.add_argument("--limit", type=int, default=None)
    p = sub.add_parser("increment", help="one working state from what the ledger gained since the work index's head (no full scan)")
    p.add_argument("--runtime", type=Path, required=True)
    p.add_argument("--ledger", type=Path, required=True)
    p.add_argument("--store", type=Path, required=True)
    p.add_argument("--index", type=Path, required=True, help="the work index (SQLite), regenerable, beside the store")
    p.add_argument("--state", required=True)
    p.add_argument("--workdir", type=Path, help="with --cut-lines: where the ledger prefix is written")
    p.add_argument("--cut-lines", type=int, default=None)
    p.add_argument("--full-check", action="store_true", help="hash every block of the processed ledger prefix")
    p.add_argument("--crash-after-freeze", action="store_true", help=argparse.SUPPRESS)
    p.add_argument("--reference-freeze", action="store_true",
                   help="validate every binding entry instead of carrying the proven head's (the reference path)")
    p.add_argument("--hard-exit-at", choices=("before_freeze", "after_freeze"), default=None, help=argparse.SUPPRESS)
    p = sub.add_parser("recover-lock", help="take over the store's writer lock only if its owner provably no longer exists")
    p.add_argument("--store", type=Path, required=True)
    p.add_argument("--index", type=Path, default=None, help="the work index whose journal must allow a resumption")
    p = sub.add_parser("reconcile", help="the control: every ledger block hashed, the index's head compared with the store")
    p.add_argument("--ledger", type=Path, required=True)
    p.add_argument("--store", type=Path, required=True)
    p.add_argument("--index", type=Path, required=True)
    p = sub.add_parser("compaction-due", help="measured compaction criteria per (table, layer); reports only, compacts nothing")
    p.add_argument("--store", type=Path, required=True)
    p.add_argument("--state", default=None)
    p = sub.add_parser("compact-due", help="the regular compaction run: compacts the due (table, layer) pairs under the writer lock, "
                                           "outside any intake; retires nothing")
    p.add_argument("--store", type=Path, required=True)
    p.add_argument("--state", default=None, help="the head state, for the PARTIAL-rows criterion")
    p.add_argument("--index", type=Path, default=None, help="without --state: the work index whose head is that state")
    p.add_argument("--dry-run", action="store_true")
    p = sub.add_parser("lifecycle", help="the working-state lifecycle plan (keeps releases, pins, recovery states, the last N); "
                                         "removes nothing")
    p.add_argument("--store", type=Path, required=True)
    p.add_argument("--index", type=Path, default=None, help="the work index: its head and a begun intake are kept")
    p.add_argument("--keep-last", type=int, default=8)
    p.add_argument("--protect", action="append", default=[], help="STATE=REASON, a further protected state")
    p = sub.add_parser("retention-plan", help="READ-ONLY: which states and segments a retention rule would retire (exact list, bytes, reasons, "
                                              "proof of recoverability) and the effect of 7, 30 and 90 days; no period is a default")
    p.add_argument("--store", type=Path, required=True)
    p.add_argument("--index", type=Path, default=None, help="the work index: its head and a begun intake are never retired")
    p.add_argument("--backup-root", type=Path, required=True, help="the CSD directory of the BACKUP role: the proof of recoverability")
    p.add_argument("--keep-last", type=int, default=8, help="the last N working states (default: the lifecycle proposal, 8)")
    p.add_argument("--retain-days", type=int, default=None, help="evaluate THIS rule in full (without it only the effects table is printed)")
    p.add_argument("--no-require-preservation", action="store_true", help="a complete verified BACKUP copy suffices as proof (default: it must "
                                                                       "also be preserved on PRESERVATION, read from the local preserve record)")
    p.add_argument("--deep", action="store_true", help="SHA-256 of every proof file on both sides (default: manifest hashes and sizes)")
    p.add_argument("--out", type=Path, default=None, help="write the full plan here (JSON)")
    p = sub.add_parser("retention-execute", help="GUARDED retirement under a recorded operator decision that names the rule; bounded in time, "
                                                 "restartable, never blocks the cycle; nothing is deleted")
    p.add_argument("--store", type=Path, required=True)
    p.add_argument("--index", type=Path, required=True)
    p.add_argument("--backup-root", type=Path, required=True)
    p.add_argument("--archive-root", type=Path, required=True, help="an existing directory on the store's volume, outside the store")
    p.add_argument("--decision", type=Path, required=True, help="the operator's decision record (JSON, schema coprepan-csd-retention-decision/v1)")
    p.add_argument("--retain-days", type=int, required=True)
    p.add_argument("--keep-last", type=int, required=True)
    p.add_argument("--by", required=True)
    p.add_argument("--plan", type=Path, default=None, help="the reviewed plan (JSON from retention-plan --out): only what it lists is retired")
    p.add_argument("--max-minutes", type=float, default=10.0)
    p.add_argument("--no-require-preservation", action="store_true")
    p = sub.add_parser("retention-restore", help="bring a retired state back from the archive (journal-checked, SHA-256, check_release)")
    p.add_argument("--store", type=Path, required=True)
    p.add_argument("--archive-root", type=Path, required=True)
    p.add_argument("--state", required=True)
    p.add_argument("--by", required=True)
    p = sub.add_parser("backup-coverage", help="READ-ONLY: the unfinished dated backup directories (size, content) and whether a later complete "
                                               "verified copy covers every file; deletes nothing")
    p.add_argument("--backup-root", type=Path, required=True)
    p.add_argument("--date", action="append", default=None, help="only these unfinished directories (default: all)")
    p.add_argument("--against", default=None, help="compare with this verified copy by hand (informative, never a cover)")
    p.add_argument("--store", type=Path, default=None, help="the store whose retention journal names retired states")
    p.add_argument("--deep", action="store_true", help="SHA-256 of every object on both sides (default: names and sizes for objects)")
    p.add_argument("--out", type=Path, default=None)
    p = sub.add_parser("copy-store", help="the controlled copy (backup, restore, relocation): the store without its copy state, "
                                          "then a full verification of the new copy")
    p.add_argument("--store", type=Path, required=True)
    p.add_argument("--to", type=Path, required=True, help="a directory that does not exist yet")
    p.add_argument("--state", action="append", default=None, help="states to verify on the copy (default: all)")
    p = sub.add_parser("backup", help="the daily controlled backup (D7): copy-store into <to-root>/<local date>/store unless today's "
                                      "copy exists (an incompletely verified one is continued), a record beside it once the required "
                                      "states pass, then retention: the newest --keep-daily copies and --keep-weekly weekly ones stay, others are "
                                      "removed if retained copies hold all of them (receipted in <to-root>/backup_log.jsonl)")
    p.add_argument("--store", type=Path, required=True)
    p.add_argument("--to-root", type=Path, required=True, help="the CSD directory of the BACKUP role (its parent must exist)")
    p.add_argument("--keep", type=int, default=None, help="verified daily copies kept, no weekly ones (default 7); not with "
                                                          "--keep-daily")
    p.add_argument("--keep-daily", type=int, default=None, help="the newest N verified copies are kept")
    p.add_argument("--keep-weekly", type=int, default=None, help="of older copies, the newest of each of the N most recent ISO "
                                                                 "weeks that have one is kept (with --keep-daily)")
    p.add_argument("--date", default=None, help=argparse.SUPPRESS)
    p.add_argument("--verify-budget-minutes", type=float, default=None,
                   help="time for verifying the states beyond the release, base and head states (always verified); states left "
                        "out are named in the record as NOT verified (default: 90)")
    p.add_argument("--reverify-days", type=float, default=None,
                   help="the longest a state whose inputs are unchanged is carried without its own full verification (CPD-0079; "
                        "default: 30, a proposal)")
    p.add_argument("--lasting", action="store_true",
                   help="the one lasting copy <to-root>/lasting (CPD-0089): only what is new is added, nothing is removed; once it is "
                        "verified, no dated full copy is made any more")
    p.add_argument("--reread-seconds", type=float, default=None,
                   help="with --lasting: time for reading again the files read longest ago (default 300)")
    p.add_argument("--reread-all", action="store_true", help="with --lasting: read every file of the copy again in this run")
    p = sub.add_parser("backup-retention", help="READ-ONLY dry run of the backup's retention: each dated copy kept or removed, why, bytes")
    p.add_argument("--backup-root", type=Path, required=True, help="the CSD directory of the BACKUP role")
    p.add_argument("--keep-daily", type=int, required=True)
    p.add_argument("--keep-weekly", type=int, required=True)
    p.add_argument("--today", default=None, help="evaluate the rule as of this date (default: today)")
    p.add_argument("--assume-daily-until", default=None, metavar="DATE",
                   help="forecast: one hypothetical copy a day after the newest real one up to DATE, each holding what that one holds")
    p.add_argument("--carry-days", type=float, default=30.0,
                   help="with --assume-daily-until: each hypothetical copy carries from the copies of this many days before (the "
                        "carried dependency at its widest; 0 = none)")
    p = sub.add_parser("preserve", help="the local-first PRESERVATION step: the newest verified backup copy is copied (copy-store: "
                                        "own copy id, own bounded and resumable verification) to <to-root>/<date>/store with "
                                        "PRESERVE_VERIFIED.json, "
                                        "unless that date is already preserved; yields to the share windows and CO.RA.PAN's share state")
    p.add_argument("--backup-root", type=Path, required=True, help="the CSD directory of the BACKUP role (the source: its newest verified copy)")
    p.add_argument("--to-root", type=Path, required=True, help="the CSD directory on PRESERVATION (its parent must exist)")
    p.add_argument("--keep", type=int, default=7, help="verified preserved copies kept (never the newest removed)")
    p.add_argument("--verify-max-minutes", type=float, default=None,
                   help="time for verifying HISTORICAL working states of the copy, beyond the file fixity and the release, base and head "
                        "states, which have no budget (default: none; what is not verified is listed in the record)")
    p.add_argument("--fixity-budget-seconds", type=float, default=None,
                   help="time per protection copy for the bounded fixity rotation after the run (BACKUP always, PRESERVATION only when "
                        "this run reached the share; default 300, 0 = off); the result is in protection_status.json")
    p.add_argument("--lasting", action="store_true",
                   help="the lasting copy <to-root>/lasting is supplemented from the local one (CPD-0089): nothing is sent twice")
    p.add_argument("--reread-seconds", type=float, default=None,
                   help="with --lasting: time for reading again the files on the share read longest ago (default 300)")
    p.add_argument("--protection-window", action="append", default=None, metavar="DAYS@HH:MM-HH:MM",
                   help="share protection window (repeatable; replaces the default mon-fri@08:00-11:30, Europe/Berlin)")
    p.add_argument("--ignore-windows", action="store_true",
                   help="the operator's order to run outside the maintenance calendar and the quiet windows (the protection window, "
                        "the pause file, CO.RA.PAN's observation and the share gate still hold)")
    p.add_argument("--workstation-checkout", type=Path, default=None, help="where .env and the sibling state are read (default: this checkout)")
    p.add_argument("--now", default=None, help=argparse.SUPPRESS)
    p.add_argument("--allow-same-volume", action="store_true", help=argparse.SUPPRESS)
    p = sub.add_parser("preserve-status", help="newest verified backup, newest preserved copy, the pending protection job and the backlog")
    p.add_argument("--backup-root", type=Path, required=True)
    p.add_argument("--to-root", type=Path, default=None)
    p.add_argument("--check-share", action="store_true", help="list the PRESERVATION directory (a few small records) instead of trusting "
                                                              "the local record of the last preserved copy")
    p.add_argument("--backlog-hours", type=float, default=None, help="warn when the oldest unpreserved verified copy is older "
                                                                     "(default: pending.max_age_hours of config/resource_policy.json)")
    p.add_argument("--now", default=None, help=argparse.SUPPRESS)
    p = sub.add_parser("cycle", help="ONE cycle of the continuous intake (lock check, intake, verify, reports); prepared, never "
                                     "scheduled by this code")
    p.add_argument("--runtime", type=Path, required=True)
    p.add_argument("--ledger", type=Path, required=True)
    p.add_argument("--store", type=Path, required=True)
    p.add_argument("--index", type=Path, required=True)
    p.add_argument("--status-dir", type=Path, required=True)
    p.add_argument("--state-prefix", default="w")
    p.add_argument("--state-after", default=None, metavar="HH:MM",
                   help="one working state a day (CPD-0089): ordinary news waits until this local time has passed since the head was "
                        "frozen. Without it (before a release, on demand) a new state is frozen at once; a withdrawal never waits")
    p.add_argument("--reset", metavar="REASON", default=None, help="a person's reset after BLOCKED_FAILURES, which only an INTEGRITY "
                                                                  "failure leaves (with --by); reversible and unknown errors retry by themselves")
    p.add_argument("--by", default=None)
    p = sub.add_parser("verify")
    p.add_argument("--store", type=Path, required=True)
    p.add_argument("--state", required=True)
    p.add_argument("--full", action="store_true")
    p = sub.add_parser("equivalence")
    p.add_argument("--store", type=Path, required=True)
    p.add_argument("--state", required=True)
    p.add_argument("--bundle", type=Path, required=True)
    p.add_argument("--record", action="store_true")
    p = sub.add_parser("refreeze")
    p.add_argument("--store", type=Path, required=True)
    p.add_argument("--state", required=True)
    p.add_argument("--as", dest="new_state", required=True)
    p = sub.add_parser("freeze", help="a RELEASE frozen from a verified working state under a recorded release decision (section 6.5); "
                                      "adds no part; never scheduled")
    p.add_argument("--store", type=Path, required=True)
    p.add_argument("--from-state", required=True, help="the verified working state the release binds (its previous_release)")
    p.add_argument("--release-id", required=True)
    p.add_argument("--decision-id", default=None)
    p.add_argument("--by", default=None)
    p.add_argument("--at", default=None, help="the decision's time (default: now, local time, ISO 8601)")
    p.add_argument("--members", type=Path, default=None, help="file with one document id per line (default: every member)")
    p.add_argument("--without-layer", action="append", default=[], dest="without_layers",
                   help="a stand-off layer the release leaves out (section 3.5; repeatable): a release refuses PROVISIONAL layers, "
                        "and leaving them out is the release's declared specification change")
    p = sub.add_parser("restate-status", help="a declared admission-status change of named layers: from the work index's head, a "
                                              "new working state whose parts of those layers are re-bound under the new status "
                                              "(rows unchanged, proven), frozen with a spec_change; the index's head moves to it")
    p.add_argument("--store", type=Path, required=True)
    p.add_argument("--index", type=Path, required=True, help="the work index whose head is restated")
    p.add_argument("--state", required=True, help="the new working state")
    p.add_argument("--layer", action="append", required=True, dest="layers", help="a layer whose status changes (repeatable)")
    p.add_argument("--status", required=True, help="the new admission status (PRODUCTION, ACCEPTED_WITH_LIMITATION, PROVISIONAL)")
    p.add_argument("--decision", default=None, help="the reference of the recorded decision (required)")
    p = sub.add_parser("restate-versions", help="a declared change of named layers from one constant version to a version per "
                                                "document: a new working state binding exactly the head's parts under the code's "
                                                "specification (no part written), frozen with a spec_change")
    p.add_argument("--store", type=Path, required=True)
    p.add_argument("--index", type=Path, required=True, help="the work index whose head is restated")
    p.add_argument("--state", required=True, help="the new working state")
    p.add_argument("--layer", action="append", required=True, dest="layers", help="a layer whose version becomes per document (repeatable)")
    p.add_argument("--decision", default=None, help="the reference of the recorded decision (required)")
    p = sub.add_parser("sizes")
    p.add_argument("--store", type=Path, required=True)
    p = sub.add_parser("views-sql")
    p.add_argument("--store", type=Path, required=True)
    p.add_argument("--state", required=True)
    p.add_argument("--out", type=Path, required=True)
    p = sub.add_parser("queries")
    p.add_argument("--store", type=Path, required=True)
    p.add_argument("--state", required=True)
    p.add_argument("--queries", type=Path, default=Path(__file__).resolve().parent / "csd_press_queries.sql")
    p = sub.add_parser("package", help="an INTERNAL archive package (BagIt + RO-Crate) of a state; never external here")
    p.add_argument("--store", type=Path)
    p.add_argument("--state")
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--cleared", type=Path, help="file with one document id per line (default: every member)")
    p.add_argument("--include-corpus-scoped", action="store_true", help="carry the corpus_scoped tables too")
    p.add_argument("--selection-decision", help="the recorded decision that chose a SUBSET's members/tables (section 10)")
    p.add_argument("--release", help="operator form: the whole release, built from the newest verified backup copy and verified")
    p.add_argument("--backup-root", type=Path, help="with --release: the CSD backup directory (default: csd_backup beside the BACKUP root)")
    p = sub.add_parser("releases", help="READ-ONLY: the releases held by verified backup copies")
    p.add_argument("--backup-root", type=Path, help="the CSD backup directory (default: csd_backup beside the BACKUP root)")
    p.add_argument("--json", action="store_true", help="one JSON line (the form a tool reads)")
    a = parser.parse_args(argv)
    if a.log and (sys.stdout is None or sys.stderr is None):
        from datetime import datetime

        a.log.parent.mkdir(parents=True, exist_ok=True)
        sys.stdout = sys.stderr = a.log.open("a", encoding="utf-8", newline="\n")
        print(f"--- {datetime.now().astimezone().isoformat(timespec='seconds')} csd_press {a.command}", flush=True)
    if a.command in ("retention-plan", "retention-execute", "retention-restore", "backup-coverage"):
        return _retention_command(a)
    if a.command == "releases":
        from coprepan.csd import distribution

        found = distribution.releases(a.backup_root or _default_backup_root())
        print(json.dumps({"releases": found}, indent=None if a.json else 1, ensure_ascii=False))
        return 0
    if a.command == "package" and a.release:
        from coprepan.csd import distribution

        if a.store or a.state or a.cleared or a.selection_decision:
            parser.error("--release builds the whole release from a backup copy: no --store, --state, --cleared or --selection-decision")
        result = distribution.package_release(a.backup_root or _default_backup_root(), a.release, a.out,
                                              repository=Path(__file__).resolve().parents[1])
        print(json.dumps(result, ensure_ascii=False))
        return 0 if result["ok"] else 1
    if a.command == "package":
        from coprepan.csd import archive, release as R, spec as S

        if not (a.store and a.state):
            parser.error("package needs --release, or --store and --state")
        store = Store(a.store)
        spec = S.load(json.loads((store.release_dir(a.state) / "CORPUS_SPEC.json").read_text(encoding="utf-8")))
        cleared = None
        if a.cleared:
            cleared = [x.strip() for x in a.cleared.read_text(encoding="utf-8").splitlines() if x.strip()]
        documents = R.binding_of(store, a.state)[0]
        forbidden = sorted(set(documents) - set(cleared)) if cleared is not None else []
        contract_dir = Path(__file__).resolve().parents[1] / "contracts" / "crosscorpus-scientific-dataset-v1"
        out = archive.package(store, spec, a.state, a.out, cleared=cleared, external=False, contract_dir=contract_dir,
                              include_corpus_scoped=a.include_corpus_scoped, selection_decision=a.selection_decision)
        t0 = time.perf_counter()
        check = archive.verify_package(a.out, forbidden=forbidden)
        print(json.dumps({"package": out, "verify_package": check, "verify_seconds": round(time.perf_counter() - t0, 3),
                          "forbidden_checked": len(forbidden)}, indent=1, default=str))
        return 0 if check["ok"] else 1
    if a.command == "views-sql":
        from coprepan.csd import views

        sql = views.view_sql(Store(a.store), a.state, root_placeholder="${PACKAGE}", allow_working_state=True)
        a.out.write_text(";\n".join(sql) + ";\n", encoding="utf-8", newline="\n")
        print(json.dumps({"statements": len(sql), "out": str(a.out)}))
        return 0
    if a.command == "queries":
        from coprepan.csd import press_qualify

        print(json.dumps(press_qualify.query_digests(a.store, a.state, a.queries), indent=1))
        return 0
    if a.command == "equivalence":
        from coprepan.csd import press_qualify

        print(json.dumps(press_qualify.bundle_equivalence(a.store, a.state, a.bundle, record=a.record), indent=1, ensure_ascii=False))
        return 0
    if a.command == "refreeze":
        from coprepan.csd import linguistic, release as R
        from coprepan.csd.identity import sha256_file

        store = Store(a.store)
        documents, cluster_of, binding, groups = R.binding_of(store, a.state)
        old = R.manifest(store, a.state)
        with store.writer("csd_press refreeze"):
            out = R.freeze(store, linguistic.spec_for_state(store, a.state), state_id=a.new_state,kind="working_state", documents=documents,
                           cluster_of=cluster_of, binding=binding, groups=groups, previous=None,
                           provenance={**old.get("provenance", {}), "refrozen_from": {
                               "state": a.state, "manifest_sha256": sha256_file(store.release_dir(a.state) / "CSD_RELEASE.json"),
                               "contract_revision": old.get("contract_revision")}},
                           readings=old.get("readings"))
        print(json.dumps({k: out[k] for k in ("release_id", "contract_revision", "manifest_sha256", "membership_sha256",
                                               "types_sha256", "registry_head", "statistics", "seconds")}, indent=1))
        return 0
    if a.command == "freeze":
        from datetime import datetime

        from coprepan.csd import linguistic, release as R

        if not a.decision_id or not a.by:
            parser.error("freeze needs --decision-id and --by (a release is frozen only under a recorded release decision)")
        members = None
        if a.members:
            members = [x.strip() for x in a.members.read_text(encoding="utf-8").splitlines() if x.strip()]
        decision = {"id": a.decision_id, "by": a.by, "at": a.at or datetime.now().astimezone().isoformat(timespec="seconds")}
        store = Store(a.store)
        with store.writer("csd_press freeze"):
            out = R.freeze_release(store, linguistic.spec_for_state(store, a.from_state), from_state=a.from_state,
                                   release_id=a.release_id, decision=decision, members=members, without_layers=a.without_layers)
        said = {k: out["readings"][k] for k in ("linguistic_layers", "quarter_selection") if out["readings"].get(k)}
        print(json.dumps({**{k: out[k] for k in ("release_id", "previous_release", "documents", "contract_revision", "manifest_sha256",
                                                 "membership_sha256", "types_sha256", "registry_head", "statistics", "seconds")},
                          **said}, indent=1))
        return 0
    if a.command == "restate-status":
        from coprepan.csd import linguistic, restate

        try:
            out = restate.restate_status(store_root=a.store, index_path=a.index, state_id=a.state, layers=a.layers, status=a.status,
                                         decision=a.decision, expected_spec=linguistic.head_spec(a.store, a.index))
        except restate.RestateRefused as error:
            print(json.dumps({"event": "restate-status", "outcome": "REFUSED", "reason": str(error)}, indent=1))
            return 3
        t0 = time.perf_counter()
        before = restate.layer_rows_digest(a.store, out["previous"], a.layers)
        after = restate.layer_rows_digest(a.store, out["state"], a.layers)
        out["rows_proof"] = {"from": before, "to": after, "identical": restate.rows_identical(before, after),
                             "seconds": round(time.perf_counter() - t0, 3)}
        print(json.dumps(out, indent=1, sort_keys=True, default=str))
        return 0 if out["rows_proof"]["identical"] else 1
    if a.command == "restate-versions":
        from coprepan.csd import linguistic, restate

        try:
            out = restate.restate_versions(store_root=a.store, index_path=a.index, state_id=a.state, layers=a.layers,
                                           decision=a.decision, expected_spec=linguistic.head_spec(a.store, a.index))
        except restate.RestateRefused as error:
            print(json.dumps({"event": "restate-versions", "outcome": "REFUSED", "reason": str(error)}, indent=1))
            return 3
        print(json.dumps(out, indent=1, sort_keys=True, default=str))
        return 0
    if a.command == "sizes":
        print(json.dumps(Store(a.store).sizes(), indent=1))
        return 0
    if a.command == "build":
        ledger = cut_ledger(a.ledger, a.cut_lines, a.workdir) if a.cut_lines else a.ledger
        out = press_build.build_state(runtime=a.runtime, ledger=ledger, store_root=a.store, workdir=a.workdir, state_id=a.state,
                                      staging=a.staging, previous=a.previous, limit=a.limit,
                                      progress=lambda x: print(json.dumps(x), file=sys.stderr, flush=True))
        print(json.dumps(out, indent=1, sort_keys=True))
        return 0
    if a.command == "increment":
        from coprepan.csd import press_incremental

        ledger = cut_ledger(a.ledger, a.cut_lines, a.workdir) if a.cut_lines else a.ledger
        io0 = _io_counters()
        out = press_incremental.build_increment(runtime=a.runtime, ledger=ledger, store_root=a.store, index_path=a.index,
                                                state_id=a.state, full_check=a.full_check, crash_after_freeze=a.crash_after_freeze,
                                                progress=lambda x: print(json.dumps(x), file=sys.stderr, flush=True),
                                                probe=_io_counters, reference_freeze=a.reference_freeze,
                                                hard_exit=a.hard_exit_at)
        io1 = _io_counters()
        mem = _peak_memory()
        out["process"] = {"peak_working_set_bytes": mem and mem[0], "peak_private_bytes": mem and mem[1],
                          **({"read_bytes": io1[0] - io0[0], "write_bytes": io1[1] - io0[1]} if io0 and io1 else {})}
        print(json.dumps(out, indent=1, sort_keys=True))
        return 0
    if a.command == "recover-lock":
        from coprepan.csd import lock_recovery

        out = lock_recovery.recover(a.store, index_path=a.index, actor="csd_press recover-lock")
        print(json.dumps(out, indent=1, sort_keys=True))
        return 0 if out["status"] in ("FREE", "RECOVERED") else 3
    if a.command == "cycle":
        from coprepan.csd import cycle, press_incremental

        if a.reset is not None:
            if not a.by:
                parser.error("--reset needs --by")
            print(json.dumps(cycle.reset(a.status_dir, by=a.by, reason=a.reset), indent=1))
            return 0

        def increment(state_id):
            return press_incremental.build_increment(runtime=a.runtime, ledger=a.ledger, store_root=a.store, index_path=a.index,
                                                     state_id=state_id, probe=_io_counters)

        from coprepan.csd import idle

        def idle_probe():                                        # nothing new: no state (OPS-2); in doubt: a normal cycle
            return idle.probe(runtime=a.runtime, ledger=a.ledger, store_root=a.store, index_path=a.index,
                              state_after=_clock(a.state_after, parser) if a.state_after else None)

        out = cycle.run_cycle(store_root=a.store, index_path=a.index, status_dir=a.status_dir, increment=increment,
                              state_prefix=a.state_prefix, idle_probe=idle_probe)
        print(json.dumps(out, indent=1, default=str))
        return {"OK": 0, "IDLE": 0, "FAILED": 1, "VERIFY_FAILED": 1, "UNKNOWN_FAILED": 1}.get(out["outcome"], 3)
    if a.command == "copy-store":
        from coprepan.csd import copying

        out = copying.copy_store(a.store, a.to, states=a.state)
        print(json.dumps(out, indent=1))
        return 0 if out["ok"] else 1
    if a.command == "backup":
        from coprepan.csd import backup

        if a.lasting:
            return _lasting_backup_command(a, parser)
        if a.keep is not None and (a.keep_daily is not None or a.keep_weekly is not None):
            parser.error("--keep and --keep-daily/--keep-weekly exclude one another")
        if a.keep_weekly is not None and a.keep_daily is None:
            parser.error("--keep-weekly goes with --keep-daily")
        keep = backup.KEEP_DEFAULT if a.keep is None else a.keep
        if keep < 1 or (a.keep_daily is not None and a.keep_daily < 1):
            parser.error("--keep and --keep-daily must be at least 1")
        if (a.keep_weekly or 0) < 0:
            parser.error("--keep-weekly must be at least 0")
        try:
            out = backup.run_backup(a.store, a.to_root, keep=keep, keep_daily=a.keep_daily, keep_weekly=a.keep_weekly or 0,
                                    today=a.date, reverify_days=a.reverify_days,
                                    verify_budget_seconds=(a.verify_budget_minutes * 60 if a.verify_budget_minutes is not None
                                                           else backup.VERIFY_BUDGET_SECONDS_DEFAULT))
        except StoreError as error:                              # an unreachable or forbidden backup root: nothing done
            print(json.dumps({"event": "backup", "outcome": "REFUSED", "blocker": str(error)}, indent=1))
            return 3
        print(json.dumps(out, indent=1, default=str))
        return backup.exit_code(out)
    if a.command == "backup-retention":
        return _backup_retention_command(a, parser)
    if a.command in ("preserve", "preserve-status"):
        return _preserve_command(a, parser)
    if a.command == "lifecycle":
        import sqlite3

        from coprepan.csd import lifecycle

        recovery = []
        if a.index and a.index.exists():
            head = _index_head(a.index)
            recovery += [head] if head else []
            db = sqlite3.connect(f"file:{a.index.as_posix()}?mode=ro", uri=True)
            try:
                recovery += [s for (s,) in db.execute("SELECT state_id FROM journal WHERE status='BEGUN'")]
            finally:
                db.close()
        protected = dict(x.split("=", 1) for x in a.protect)
        try:
            out = lifecycle.plan(Store(a.store), keep_last=a.keep_last, recovery=recovery, protected=protected)
        except lifecycle.LifecycleRefused as error:              # fail closed: no candidate list at all
            print(json.dumps({"event": "lifecycle", "outcome": "REFUSED", "blocker": str(error)}, indent=1))
            return 3
        print(json.dumps(out, indent=1))
        return 0
    if a.command == "compact-due":
        from coprepan.csd import compaction

        state = a.state or (_index_head(a.index) if a.index and a.index.exists() else None)
        store = Store(a.store)
        with store.writer("csd_press compact-due"):
            out = compaction.run_due(store, state_id=state, dry_run=a.dry_run)
        print(json.dumps(out, indent=1))
        return 0
    if a.command == "compaction-due":
        from coprepan.csd import compaction

        print(json.dumps(compaction.due(Store(a.store), state_id=a.state), indent=1))
        return 0
    if a.command == "reconcile":
        from coprepan.csd import press_incremental

        print(json.dumps(press_incremental.rebuild_check(ledger=a.ledger, store_root=a.store, index_path=a.index), indent=1))
        return 0
    if a.command == "verify":
        print(json.dumps(verify.verify_state(Store(a.store), a.state, full=a.full), indent=1))
        return 0
    return 2


def _retention_command(a) -> int:
    """Retention planning (read-only), the guarded execution and the unfinished-backup coverage check. Exit codes: 0 done / nothing to do /
    covered, 1 failed, 3 refused, blocked, partial or not covered (a person or the next window may act)."""
    from coprepan.csd import backup_coverage, lifecycle, retention

    if a.command == "retention-plan":
        store = Store(a.store)
        try:
            facts = retention.gather(store, index_path=a.index, backup_root=a.backup_root, require_preservation=not a.no_require_preservation)
        except lifecycle.LifecycleRefused as error:
            print(json.dumps({"event": "retention-plan", "outcome": "REFUSED", "blocker": str(error)}, indent=1))
            return 3
        out: dict = {"event": "retention-plan", "read_only": True, "store": str(a.store),
                     "effects": retention.effects(store, keep_last=a.keep_last, facts=facts)}
        if a.retain_days is not None:
            full = retention.plan(store, retain_days=a.retain_days, keep_last=a.keep_last, facts=facts, deep=a.deep)
            if a.out:
                a.out.write_text(json.dumps(full, indent=1, sort_keys=True, default=str) + "\n", encoding="utf-8", newline="\n")
            full["states"]["retire"] = f"{len(full['states']['retire'])} listed in --out" if a.out else full["states"]["retire"]
            full["segments"]["retire"] = f"{len(full['segments']['retire'])} listed in --out" if a.out else full["segments"]["retire"]
            full["states"]["retained"] = f"{len(full['states']['retained'])} states, each with its reasons in --out" if a.out else full["states"]["retained"]
            out["plan"] = full
        print(json.dumps(out, indent=1, sort_keys=True, default=str))
        return 0
    if a.command == "retention-execute":
        reviewed = None
        if a.plan:
            plan = json.loads(a.plan.read_text(encoding="utf-8"))
            reviewed = {"states": [r["state"] for r in plan["states"]["retire"]], "segments": [c["segment"] for c in plan["segments"]["retire"]]}
        out = retention.execute(a.store, decision_file=a.decision, archive_root=a.archive_root, backup_root=a.backup_root, index_path=a.index,
                                retain_days=a.retain_days, keep_last=a.keep_last, by=a.by, max_seconds=a.max_minutes * 60,
                                reviewed_plan=reviewed, require_preservation=not a.no_require_preservation)
        print(json.dumps(out, indent=1, sort_keys=True, default=str))
        return {"DONE": 0, "NOTHING_TO_DO": 0}.get(out["outcome"], 3)
    if a.command == "retention-restore":
        try:
            out = retention.restore_state(a.store, a.archive_root, a.state, by=a.by)
        except retention.RetentionRefused as error:
            print(json.dumps({"event": "retention-restore", "outcome": "REFUSED", "blocker": str(error)}, indent=1))
            return 3
        print(json.dumps(out, indent=1, sort_keys=True))
        return 0 if out["restored"] else 1
    retired = [e["state"] for e in retention.journal(a.store) if e["event"] == "STATE_RETIRED"] if a.store else []
    names = a.date or [i["directory"] for i in backup_coverage.unfinished(a.backup_root)]
    results = [backup_coverage.coverage(a.backup_root, n, against=a.against, deep=a.deep, retired_states=retired) for n in names]
    if a.out:
        a.out.write_text(json.dumps(results, indent=1, sort_keys=True, default=str) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(results, indent=1, sort_keys=True, default=str))
    return 0 if results and all(r["covered"] for r in results) else 3


def _lexically_inside(path: Path, root: Path) -> bool:
    """Share paths are compared lexically (never ``resolve()``: a DFS path resolves to a backend the workstation has no logon for)."""
    import os

    a, b = os.path.normcase(os.path.abspath(path)), os.path.normcase(os.path.abspath(root))
    return a == b or a.startswith(b.rstrip("\\/") + os.sep)


def _clock(text: str, parser) -> str:
    from datetime import time as clock_time

    try:
        return clock_time.fromisoformat(text).strftime("%H:%M")
    except ValueError:
        parser.error(f"--state-after {text!r} is not HH:MM")


def _lasting_backup_command(a, parser) -> int:
    from coprepan.csd import backup, lasting

    if any(x is not None for x in (a.keep, a.keep_daily, a.keep_weekly, a.date)):
        parser.error("--lasting keeps one copy and removes nothing: no --keep, --keep-daily, --keep-weekly or --date")
    try:
        out = lasting.run_backup(a.store, a.to_root, reverify_days=a.reverify_days, reread_all=a.reread_all,
                                 reread_seconds=lasting.REREAD_SECONDS_DEFAULT if a.reread_seconds is None else a.reread_seconds,
                                 verify_budget_seconds=(a.verify_budget_minutes * 60 if a.verify_budget_minutes is not None
                                                        else backup.VERIFY_BUDGET_SECONDS_DEFAULT))
    except StoreError as error:
        print(json.dumps({"event": "backup", "kind": "lasting", "outcome": "REFUSED", "blocker": str(error)}, indent=1))
        return 3
    print(json.dumps(out, indent=1, default=str))
    return backup.exit_code(out)


def _backup_retention_command(a, parser) -> int:
    """The dry run of CPD-0087. Reads the backup root only; removes and writes nothing."""
    from datetime import date, datetime, time as clock_time, timedelta, timezone

    from coprepan.csd import backup, backup_retention

    if not a.backup_root.is_dir():
        print(json.dumps({"event": "backup_retention_plan", "outcome": "REFUSED", "blocker": f"{a.backup_root} is no directory"}))
        return 3
    actual = datetime.now().astimezone().date().isoformat()
    if a.assume_daily_until and backup.read_record(a.backup_root / backup.LASTING):
        parser.error("no forecast: a verified lasting copy exists, so no further dated copy is made (CPD-0089)")
    try:
        today = date.fromisoformat(a.today or a.assume_daily_until or actual)
        hypothetical = []
        if a.assume_daily_until:
            newest = backup.newest_verified(a.backup_root)
            if newest is None:
                parser.error("a forecast needs a verified copy")
            day, last = date.fromisoformat(newest[0]), date.fromisoformat(a.assume_daily_until)
            while (day := day + timedelta(days=1)) <= last:
                hypothetical.append(day.isoformat())
        now = None if today.isoformat() <= actual else datetime.combine(today, clock_time(22), timezone.utc)
        out = backup_retention.plan(a.backup_root, keep_daily=a.keep_daily, keep_weekly=a.keep_weekly, today=today.isoformat(),
                                    now=now, hypothetical=hypothetical, carry_days=a.carry_days)
    except ValueError as error:
        parser.error(str(error))
    print(json.dumps(out, indent=1))
    return 0


def _preserve_command(a, parser) -> int:
    from datetime import datetime, timezone

    from coprepan import resource_policy as R
    from coprepan import storage_roots
    from coprepan.csd import preserve

    checkout = Path(__file__).resolve().parents[1]
    policy = R.load_policy(R.default_policy_path(checkout))
    now = datetime.fromisoformat(a.now).astimezone(timezone.utc) if a.now else None
    if a.command == "preserve-status":
        hours = a.backlog_hours if a.backlog_hours is not None else policy.pending_max_age_hours
        out = preserve.status(a.backup_root, a.to_root, now=now, backlog_hours=hours, check_share=a.check_share)
        print(json.dumps(out, indent=1, default=str))
        return preserve.status_exit(out)
    if a.keep < 1:
        parser.error("--keep must be at least 1")
    env = storage_roots.workstation_environment(a.workstation_checkout or checkout)
    preservation, backup_role = env.get("COPREPAN_PRESERVATION_ROOT", "").strip(), env.get("COPREPAN_BACKUP_ROOT", "").strip()
    refusal = None
    if preservation and not _lexically_inside(a.to_root, Path(preservation)):
        refusal = f"{a.to_root} does not lie under COPREPAN_PRESERVATION_ROOT: the PRESERVATION copy goes to the PRESERVATION role"
    elif preservation and _lexically_inside(a.backup_root, Path(preservation)):
        refusal = f"{a.backup_root} lies under COPREPAN_PRESERVATION_ROOT: the BACKUP copy is local, not on the share"
    elif backup_role and (_lexically_inside(a.to_root, Path(backup_role)) or _lexically_inside(a.backup_root, Path(backup_role))):
        refusal = "COPREPAN_BACKUP_ROOT is the backup of PRESERVATION and takes no CSD copies"
    if refusal:
        print(json.dumps({"event": "preserve", "outcome": "REFUSED", "blocker": refusal}, indent=1))
        return 3
    windows = [preserve.parse_window(w) for w in a.protection_window] if a.protection_window else None
    runtime = Path(env["COPREPAN_WORKSPACE_ROOT"]) if env.get("COPREPAN_WORKSPACE_ROOT", "").strip() and \
        Path(env["COPREPAN_WORKSPACE_ROOT"]).is_dir() else None
    gate = R.ShareGate(runtime, policy, env=env) if runtime is not None else None

    def clock():
        return now or datetime.now(timezone.utc)

    def hold():
        return preserve.share_hold(policy, runtime, env, clock(), windows=windows, ignore_windows=a.ignore_windows, gate=gate)

    budget = preserve.budgets(policy, clock(), env)
    if a.lasting:
        from coprepan.csd import lasting

        out = lasting.run_preserve(a.backup_root, a.to_root, hold=hold, max_bytes_per_second=budget["max_bytes_per_second"],
                                   max_minutes=budget["max_minutes"], require_other_volume=not a.allow_same_volume,
                                   on_share_failure=gate.failed if gate else None, on_share_success=gate.succeeded if gate else None,
                                   verify_max_minutes=a.verify_max_minutes, fixity_budget_seconds=a.fixity_budget_seconds,
                                   reread_seconds=lasting.REREAD_SECONDS_DEFAULT if a.reread_seconds is None else a.reread_seconds)
        out["budget"] = budget
        print(json.dumps(out, indent=1, default=str))
        return preserve.exit_code(out)
    try:
        out = preserve.run_preserve(a.backup_root, a.to_root, keep=a.keep, hold=hold, max_bytes_per_second=budget["max_bytes_per_second"],
                                    max_minutes=budget["max_minutes"], require_other_volume=not a.allow_same_volume,
                                    on_share_failure=gate.failed if gate else None, on_share_success=gate.succeeded if gate else None,
                                    verify_max_minutes=a.verify_max_minutes,
                                    fixity_budget_seconds=a.fixity_budget_seconds if a.fixity_budget_seconds is not None
                                    else preserve.protection.BUDGET_SECONDS_DEFAULT)
    except StoreError as error:                                  # an unusable root: nothing done
        print(json.dumps({"event": "preserve", "outcome": "REFUSED", "blocker": str(error)}, indent=1))
        return 3
    out["budget"] = budget
    print(json.dumps(out, indent=1, default=str))
    return preserve.exit_code(out)


def _index_head(index: Path) -> str | None:
    """The head state of a work index (read only), or ``None``."""
    import sqlite3

    db = sqlite3.connect(f"file:{index.as_posix()}?mode=ro", uri=True)
    try:
        head = db.execute("SELECT value FROM meta WHERE key='head'").fetchone()
    finally:
        db.close()
    return json.loads(head[0])["state"] if head else None


def _peak_memory() -> tuple[int, int] | None:
    """(peak working set, peak private commit) of this process (Windows; None elsewhere). The working set counts mapped file
    pages too (reclaimable); the private commit is the memory the process itself holds."""
    if sys.platform != "win32":
        return None
    import ctypes
    from ctypes import wintypes

    class PMC(ctypes.Structure):
        _fields_ = [("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD), ("PeakWorkingSetSize", ctypes.c_size_t),
                    ("WorkingSetSize", ctypes.c_size_t), ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
                    ("QuotaPagedPoolUsage", ctypes.c_size_t), ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                    ("QuotaNonPagedPoolUsage", ctypes.c_size_t), ("PagefileUsage", ctypes.c_size_t), ("PeakPagefileUsage", ctypes.c_size_t)]

    pmc = PMC()
    pmc.cb = ctypes.sizeof(PMC)
    k32, psapi = ctypes.WinDLL("kernel32"), ctypes.WinDLL("psapi")
    k32.GetCurrentProcess.restype = wintypes.HANDLE
    psapi.GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.POINTER(PMC), wintypes.DWORD]
    ok = psapi.GetProcessMemoryInfo(k32.GetCurrentProcess(), ctypes.byref(pmc), pmc.cb)
    return (int(pmc.PeakWorkingSetSize), int(pmc.PeakPagefileUsage)) if ok else None


def _io_counters() -> tuple[int, int] | None:
    """(bytes read, bytes written) by this process so far (Windows; None elsewhere) -- every file, the OS cache included."""
    if sys.platform != "win32":
        return None
    import ctypes

    class IOC(ctypes.Structure):
        _fields_ = [(n, ctypes.c_ulonglong) for n in ("ReadOperationCount", "WriteOperationCount", "OtherOperationCount",
                                                      "ReadTransferCount", "WriteTransferCount", "OtherTransferCount")]

    from ctypes import wintypes

    c = IOC()
    k32 = ctypes.WinDLL("kernel32")
    k32.GetCurrentProcess.restype = wintypes.HANDLE
    k32.GetProcessIoCounters.argtypes = [wintypes.HANDLE, ctypes.POINTER(IOC)]
    if not k32.GetProcessIoCounters(k32.GetCurrentProcess(), ctypes.byref(c)):
        return None
    return int(c.ReadTransferCount), int(c.WriteTransferCount)


if __name__ == "__main__":
    sys.exit(main())
