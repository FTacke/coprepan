"""Record one review verdict of the admission condition ``own_editorial_material_only`` (``coprepan.own_material``).

    python scripts/record_own_material_verdict.py --ledger <ws>/scientific/processing.jsonl --fetch <fetch_id> \\
        --verdict own_editorial --by "<reviewer_id>" --evidence "<what shows it>"

The document and its BODY digest are read from the latest processing ledger row of the fetch (read only); the entry is appended to
``config/validation/own_material_verdicts.json``. It takes effect on the document when it is processed again by name
(``scripts/scientific_processing.py reprocess``). No network, nothing written to the workspace.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

REPOSITORY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPOSITORY / "src"))

from coprepan import own_material as OM, registry  # noqa: E402
from coprepan.canonical import write_bytes_atomic  # noqa: E402


def ledger_row(ledger: Path, fetch_id: str) -> dict | None:
    found = None
    with open(ledger, encoding="utf-8") as handle:
        for line in handle:
            if fetch_id in line:
                row = json.loads(line)
                if row.get("fetch_id") == fetch_id:
                    found = row
    return found


def record(root: Path, row: dict, *, verdict: str, by: str, evidence: str, at: str | None = None) -> dict:
    """Append one checked entry to the register under ``root`` and return it."""
    reg = registry.load_registry(root / "config" / "outlet_registry.json")
    if row.get("outlet_id") not in OM.conditioned_outlets(reg):
        raise OM.VerdictError(f"{row.get('outlet_id')}: the outlet carries no admission condition")
    entry = OM.check_entry({
        "outlet_id": row["outlet_id"], "fetch_id": row["fetch_id"], "document_id": row.get("document_id") or "",
        "body_canonical_sha256": row.get("body_canonical_sha256") or "", "verdict": verdict, "reviewed_by": by,
        "reviewed_at": at or datetime.now(timezone.utc).isoformat(timespec="seconds"), "evidence": evidence})
    OM.load_verdicts(root)                              # the register as it is must be readable before anything is added
    if by not in OM.load_reviewers(root):
        raise OM.VerdictError(f"{by!r} is not in the reviewer register ({OM.REVIEWERS_PATH})")
    path = root / OM.VERDICTS_PATH
    data = json.loads(path.read_text(encoding="utf-8"))
    data["verdicts"].append(entry)
    write_bytes_atomic(path, (json.dumps(data, ensure_ascii=False, indent=1) + "\n").encode("utf-8"))
    return entry


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--ledger", type=Path, required=True)
    parser.add_argument("--fetch", required=True)
    parser.add_argument("--verdict", choices=(OM.OWN, OM.NOT_OWN_VERDICT), required=True)
    parser.add_argument("--by", required=True)
    parser.add_argument("--evidence", required=True)
    a = parser.parse_args(argv)
    row = ledger_row(a.ledger, a.fetch)
    if row is None:
        print(f"no processing ledger row for {a.fetch}", file=sys.stderr)
        return 2
    print(json.dumps(record(REPOSITORY, row, verdict=a.verdict, by=a.by, evidence=a.evidence), ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
