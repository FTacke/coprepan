"""The linguistic layers of the shared Linguistic Annotation over the STORED tokens of the Corpus Supply Database
(docs/nlp/MORPH_POST_LAYER.md section 7). The default is a dry run that writes nothing. **PREPARED, INACTIVE**: every write step needs
a switch in ``config/scientific/linguistic_layers.json``, which switches nothing on.

    python scripts/linguistic_backfill.py plan      --store <csd/store> (--state <id> | --index <index.sqlite>) [--compute N]
    python scripts/linguistic_backfill.py introduce --store <...> --index <...> --state <new id>
    python scripts/linguistic_backfill.py backfill  --store <...> --index <...> --state <new id> --workdir <dir> [--max-documents N]
    python scripts/linguistic_backfill.py remove    --store <...> --index <...> --state <new id> --decision CPD-nnnn
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from coprepan import linguistic_layers as LL  # noqa: E402
from coprepan.csd import linguistic  # noqa: E402


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = parser.add_subparsers(dest="command")
    for name in ("plan", "introduce", "backfill", "remove"):
        p = sub.add_parser(name)
        p.add_argument("--store", type=Path, required=True)
        p.add_argument("--index", type=Path, required=name != "plan", help="the work index whose head is meant")
        p.add_argument("--layer", action="append", dest="layers", choices=sorted(LL.LAYERS),
                       help="default: every layer (plan, remove); the layers switched on for new documents (introduce) or backfill")
        if name == "plan":
            p.add_argument("--state", default=None, help="the state to look at (default: the head of --index, read only)")
            p.add_argument("--compute", type=int, default=0, metavar="N", help="compute N documents in memory, write nothing")
        else:
            p.add_argument("--state", required=True, help="the new working state")
        if name == "backfill":
            p.add_argument("--workdir", type=Path, required=True, help="the backfill's journal (resumption), outside the store")
            p.add_argument("--batch-documents", type=int, default=2000)
            p.add_argument("--max-documents", type=int, default=None, help="a slice: at most so many documents in this run")
        if name == "remove":
            p.add_argument("--decision", required=True)
    a = parser.parse_args(argv)
    if a.command is None:
        parser.print_help()
        return 2
    try:
        layers = a.layers or list(LL.LAYERS)
        if not a.layers and a.command in ("introduce", "backfill"):
            # what is switched on; with nothing switched on the step is asked for every layer and refused
            layers = list(LL.load_switches().layers("backfill" if a.command == "backfill" else "new_documents")) or layers
        if a.command == "plan":
            if not a.state and not a.index:
                parser.error("plan needs --state or --index")
            out = linguistic.plan(store_root=a.store, state_id=a.state or linguistic.head_of_index(a.index), layers=layers,
                                  compute=a.compute)
        elif a.command == "introduce":
            out = linguistic.introduce(store_root=a.store, index_path=a.index, state_id=a.state, layers=layers)
        elif a.command == "remove":
            out = linguistic.remove(store_root=a.store, index_path=a.index, state_id=a.state, layers=layers, decision=a.decision)
        else:
            out = linguistic.backfill(store_root=a.store, index_path=a.index, state_id=a.state, layers=layers, workdir=a.workdir,
                                      batch_documents=a.batch_documents, max_documents=a.max_documents,
                                      progress=lambda p: print(json.dumps(p), file=sys.stderr, flush=True))
    except (linguistic.LinguisticRefused, LL.SwitchRefused) as error:
        print(json.dumps({"event": a.command, "outcome": "REFUSED", "reason": str(error)}, indent=1))
        return 3
    print(json.dumps(out, indent=1, sort_keys=True, default=str))
    return 1 if out.get("failed") or out.get("token_parts_unchanged") is False else 0


if __name__ == "__main__":
    raise SystemExit(main())
