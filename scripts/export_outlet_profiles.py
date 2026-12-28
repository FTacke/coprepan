"""Write the outlet-profile side table ``coprepan-outlet-profile/v1`` from the registry (CPD-0080). No request.

    python scripts/export_outlet_profiles.py [--out-dir <dir>] [--require <file of outlet ids>]

The file is named ``coprepan-outlet-profile-v1_<registry sha256>.json`` (default directory ``config/outlet_profiles``) and is
never replaced: an identical file is left as it is, a different one under the same name is a refusal. ``--require`` names the
outlet ids of a release's outlets table, one per line; a missing one refuses the export. A consumer pins the printed
``sha256``. Columns, values and definitions: ``docs/corpus_supply/OUTLET_PROFILE_INTERFACE.md``.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPOSITORY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPOSITORY / "src"))

from coprepan import outlet_profile  # noqa: E402
from coprepan.canonical import record_json, sha256_bytes  # noqa: E402


def required_ids(path: Path) -> list[str]:
    lines = (line.strip() for line in path.read_text(encoding="utf-8-sig").splitlines())
    ids = [line for line in lines if line and line != outlet_profile.JOIN_KEY and not line.startswith("#")]
    if not ids:
        raise outlet_profile.OutletProfileError(f"{path.name} names no outlet id")
    return ids


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--out-dir", type=Path)
    parser.add_argument("--require", type=Path)
    parser.add_argument("--repository", type=Path, default=REPOSITORY)
    arguments = parser.parse_args(argv)
    config = arguments.repository / "config"
    try:
        require = required_ids(arguments.require) if arguments.require else []
        table = outlet_profile.build(config / "outlet_registry.json", require=require)
    except outlet_profile.OutletProfileError as error:
        print(f"refused: {error}", file=sys.stderr)
        return 1
    content = record_json(table)
    out = (arguments.out_dir or config / "outlet_profiles") / outlet_profile.table_name(table["registry_sha256"])
    out.parent.mkdir(parents=True, exist_ok=True)
    try:
        with out.open("xb") as handle:
            handle.write(content)
    except FileExistsError:
        if out.read_bytes() != content:
            print(f"refused: {out.name} exists with other content; a table is never replaced", file=sys.stderr)
            return 2
    print(json.dumps({"file": out.name, "sha256": sha256_bytes(content), "rows": len(table["rows"]),
                      "registry_sha256": table["registry_sha256"], "required_checked": len(set(require))}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
