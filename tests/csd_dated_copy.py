"""A dated full copy as it was made before CPD-0089, built by a test. No production code makes one any more; the directories that
still exist must stay readable."""

from __future__ import annotations

import json
from pathlib import Path

from coprepan.csd import backup as B, copying
from coprepan.csd.store import utc_now


def make_dated_copy(store_root: Path, backup_root: Path, day: str) -> Path:
    dated = backup_root / day
    dated.parent.mkdir(parents=True, exist_ok=True)
    out = copying.copy_store(store_root, dated / B.COPY_DIR)
    assert out["ok"], out
    record = {"created_by": B.CREATED_BY, "date": day, "at": utc_now(), "ok": True, "source": str(store_root), "copy": B.COPY_DIR,
              "copy_id": out["copy_id"], "files_copied": out["files_copied"], "bytes_copied": out["bytes_copied"],
              "verified": out["verified"], "not_verified": [], "verification_complete": True}
    (dated / B.RECORD).write_text(json.dumps(record, indent=1), encoding="utf-8")
    return dated
