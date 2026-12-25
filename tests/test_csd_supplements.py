"""The code book supplements of a release (``docs/crosscorpus/CSD_PRESS_SUPPLEMENTS.json``) stay as recorded and stay fit to
leave the machine: the research distribution hashes the file on disk and refuses machine paths and credentials."""

import hashlib
import json
import re
from pathlib import Path

CROSSCORPUS = Path(__file__).resolve().parents[1] / "docs" / "crosscorpus"
RECORD = json.loads((CROSSCORPUS / "CSD_PRESS_SUPPLEMENTS.json").read_text(encoding="utf-8"))
#: what the distribution's producer refuses (CO.RA.PAN scientific_dataset/distribution.py, ``_supplements``)
NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,79}\.(md|csv|json|pdf|txt)")
LEAK = re.compile(r"(?<![A-Za-z])[A-Za-z]:[\\/]{1,2}[A-Za-z]|\\\\\\\\[A-Za-z]|/(home|Users|scratch|projects)/|PRIVATE KEY-----"
                  r"|hf_[A-Za-z0-9]{20}|sk-[A-Za-z0-9]{20}")


def test_every_recorded_supplement_is_the_file_on_disk():
    seen = []
    for release in RECORD["releases"]:
        assert re.fullmatch(r"[0-9a-f]{64}", release["release_manifest_sha256"])
        for entry in release["supplements"]:
            data = (CROSSCORPUS / entry["file"]).read_bytes()
            assert (len(data), hashlib.sha256(data).hexdigest()) == (entry["bytes"], entry["sha256"]), entry["file"]
            assert b"\r" not in data, entry["file"]
            assert NAME.fullmatch(entry["file"]) and not LEAK.search(data.decode("utf-8")), entry["file"]
            seen.append((release["release_id"], entry["file"]))
    assert seen and len(seen) == len(set(seen))


def test_every_code_book_and_limitation_file_beside_the_record_is_in_it():
    listed = {e["file"] for r in RECORD["releases"] for e in r["supplements"]}
    beside = [p.name for kind in ("CODEBOOK", "LIMITATIONS") for p in CROSSCORPUS.glob(f"CSD_PRESS_{kind}_*")]
    assert set(beside) == listed
