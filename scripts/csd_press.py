"""CO.PRE.PAN scientific dataset (CSD): build working states from the native layer objects, and qualify them.

    python scripts/csd_press.py build --runtime <workspace> --ledger <pinned ledger copy> --store <dir> --workdir <dir>
                                      --state <id> [--previous <id>] [--staging] [--cut-lines N] [--limit N]
    python scripts/csd_press.py verify --store <dir> --state <id> [--full]
    python scripts/csd_press.py equivalence --store <dir> --state <id> --bundle <analysis bundle dir> [--record]
    python scripts/csd_press.py refreeze --store <dir> --state <id> --as <new id>
    python scripts/csd_press.py sizes --store <dir>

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
from coprepan.csd.store import Store  # noqa: E402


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


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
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
    p.add_argument("--store", type=Path, required=True)
    p.add_argument("--state", required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--cleared", type=Path, help="file with one document id per line (default: every member)")
    p.add_argument("--include-corpus-scoped", action="store_true", help="carry the corpus_scoped tables too")
    p.add_argument("--selection-decision", help="the recorded decision that chose a SUBSET's members/tables (section 10)")
    a = parser.parse_args(argv)
    if a.command == "package":
        from coprepan.csd import archive, release as R, spec as S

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
        from coprepan.csd import press, release as R
        from coprepan.csd.identity import sha256_file

        store = Store(a.store)
        documents, cluster_of, binding, groups = R.binding_of(store, a.state)
        old = R.manifest(store, a.state)
        with store.writer("csd_press refreeze"):
            out = R.freeze(store, press.load_spec(), state_id=a.new_state, kind="working_state", documents=documents,
                           cluster_of=cluster_of, binding=binding, groups=groups, previous=None,
                           provenance={**old.get("provenance", {}), "refrozen_from": {
                               "state": a.state, "manifest_sha256": sha256_file(store.release_dir(a.state) / "CSD_RELEASE.json"),
                               "contract_revision": old.get("contract_revision")}},
                           readings=old.get("readings"))
        print(json.dumps({k: out[k] for k in ("release_id", "contract_revision", "manifest_sha256", "membership_sha256",
                                               "types_sha256", "registry_head", "statistics", "seconds")}, indent=1))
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
    if a.command == "verify":
        print(json.dumps(verify.verify_state(Store(a.store), a.state, full=a.full), indent=1))
        return 0
    return 2


if __name__ == "__main__":
    sys.exit(main())
