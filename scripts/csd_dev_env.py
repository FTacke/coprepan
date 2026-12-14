"""Create the development environment of the scientific dataset (CSD) implementation -- offline and hash-checked.

    python scripts/csd_dev_env.py create <venv directory>

The wheelhouse is named by the environment variable ``COPREPAN_WHEELHOUSE`` (no path in tracked code, AGENTS.md section 6); unset
or missing is a refusal. The environment sees the shared interpreter's packages read-only (``--system-site-packages``: pytest and
the NLP instrument), and gets the two CSD libraries of ``config/stack/csd-requirements.txt`` with ``--require-hashes --no-index``.
The shared interpreter is never changed. Status of the two pins: CANDIDATE, NOT ADOPTED.
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

REPOSITORY = Path(__file__).resolve().parents[1]
REQUIREMENTS = REPOSITORY / "config" / "stack" / "csd-requirements.txt"


def create(target: Path) -> int:
    wheelhouse = os.environ.get("COPREPAN_WHEELHOUSE")
    if not wheelhouse or not Path(wheelhouse).is_dir():
        print("refused: COPREPAN_WHEELHOUSE is unset or not a directory", file=sys.stderr)
        return 2
    if target.exists():
        print(f"refused: {target} exists; an environment is created once", file=sys.stderr)
        return 2
    subprocess.run([sys.executable, "-m", "venv", "--system-site-packages", str(target)], check=True)
    python = target / ("Scripts" if os.name == "nt" else "bin") / ("python.exe" if os.name == "nt" else "python")
    subprocess.run([str(python), "-m", "pip", "install", "--no-index", "--find-links", wheelhouse, "--require-hashes",
                    "--no-deps", "-r", str(REQUIREMENTS)], check=True)
    out = subprocess.run([str(python), "-c", "import pyarrow, duckdb; print(pyarrow.__version__, duckdb.__version__)"],
                         check=True, capture_output=True, text=True).stdout.split()
    print({"pyarrow": out[0], "duckdb": out[1], "environment": str(target)})
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] != "create":
        print(__doc__, file=sys.stderr)
        sys.exit(2)
    sys.exit(create(Path(sys.argv[2])))
