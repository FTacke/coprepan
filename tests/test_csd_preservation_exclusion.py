"""The CSD protection copies on PRESERVATION (``<COPREPAN_PRESERVATION_ROOT>/csd``, operator addendum 2 of 2026-12-17, local-first) are
not preserved production objects: the backup of the PRESERVATION primary does not list, hash, copy or count them.

Standard library only; everything below ``tmp_path``.
"""

from __future__ import annotations

import importlib.util
import types
from datetime import datetime, timezone
from pathlib import Path

import pytest

from coprepan import preservation_migration as M
from coprepan import preservation_target
from coprepan import primary_backup as B
from coprepan import release_contract as RC
from coprepan import storage_roots

NOON = datetime(2026, 11, 16, 12, 0, tzinfo=timezone.utc)
LIMITS = {"workers": 1, "max_bytes_per_second": 0, "max_minutes": 60, "fixity_objects_per_run": 2, "fixity_bytes_per_run": 1 << 20,
          "fixity_cycle_max_days": 90, "restore_samples": 2, "receipt_warning_hours": 72, "receipt_failure_hours": 336}


def _put(root: Path, relative: str, data: bytes) -> Path:
    path = root.joinpath(*relative.split("/"))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return path


def _csd_tree(primary: Path, n: int = 5) -> list[Path]:
    """What the preserve step leaves on the share: dated copies with their records, a staging directory, a log."""
    out = [_put(primary, f"csd/2026-12-16/store/objects/{i:02d}/o{i}.parquet", f"csd object {i}".encode()) for i in range(n)]
    out += [_put(primary, "csd/2026-12-16/PRESERVE_VERIFIED.json", b"{}"), _put(primary, "csd/preserve_log.jsonl", b"{}\n"),
            _put(primary, "csd/.staging-2026-12-17-abcd1234/store/x.bin", b"half")]
    return out


@pytest.fixture()
def primary_and_backup(tmp_path, monkeypatch):
    primary, backup = tmp_path / "newfs" / "coprepan", tmp_path / "d" / "backup"
    primary.mkdir(parents=True)
    preservation_target.initialise_target(primary, "coprepan-test-primary", operator="test", now=NOON)
    for n in range(6):
        _put(primary, f"preservation/raw/o{n}.bin", f"write-once object {n}".encode())
    monkeypatch.setattr(storage_roots, "volume_of", lambda root: 1 if "newfs" in str(root) else 2)
    B.init_root(backup, primary=primary, operator="test")
    return primary, backup


def _full(primary: Path, backup: Path) -> dict:
    base = B.baseline_of_primary(primary)
    assert B.copy(primary, backup, base)["ok"] and B.verify(backup, base)["ok"]
    B.write_receipt(backup, {"written_at": "2026-11-13T05:04:18Z", "mode": B.MODE_FULL, "primary_target_id": "coprepan-test-primary",
                             "objects": base["files"], "bytes": base["bytes"], "tree_sha256": base["tree_sha256"],
                             "produced_from_primary": True, "verified_against_primary": True,
                             "last_full_verification_at": "2026-11-13T05:04:18Z"})
    return base


def _incremental(primary: Path, backup: Path, tmp_path: Path, name: str) -> dict:
    return B.run_incremental(primary, backup, scratch=tmp_path / f"scratch-{name}", limits=LIMITS)


# --- release_contract.tree_listing ------------------------------------------------------------------------------------


def test_tree_listing_leaves_out_named_top_level_directories_only_when_asked(tmp_path):
    root = tmp_path / "root"
    _put(root, "a/one.bin", b"1")
    _put(root, "csd/two.bin", b"2")
    _put(root, "a/csd/three.bin", b"3")                                  # not top level: listed
    default = [e["path"] for e in RC.tree_listing(root)]
    assert default == ["a/csd/three.bin", "a/one.bin", "csd/two.bin"]    # the default is unchanged
    skipped = [e["path"] for e in RC.tree_listing(root, skip_top_level=("csd",))]
    assert skipped == ["a/csd/three.bin", "a/one.bin"]
    assert RC.tree_digest(root) != RC.record_set_digest(RC.tree_listing(root, skip_top_level=("csd",)))
    plain = tmp_path / "plain"
    _put(plain, "csd", b"a top-level FILE named csd is an object")
    assert [e["path"] for e in RC.tree_listing(plain, skip_top_level=("csd",))] == ["csd"]


# --- preservation_migration.baseline / primary_backup.baseline_of_primary ----------------------------------------------------


def test_the_primary_baseline_leaves_out_csd_and_the_migration_baseline_is_unchanged(primary_and_backup):
    primary, _ = primary_and_backup
    plain = B.baseline_of_primary(primary)
    _csd_tree(primary)
    assert [o["path"] for o in M.baseline(primary)["objects"] if o["path"].startswith("csd/")]      # the migration still sees every file
    with_csd = B.baseline_of_primary(primary)
    assert with_csd["files"] == plain["files"] and with_csd["tree_sha256"] == plain["tree_sha256"]
    assert not [o for o in with_csd["objects"] if o["path"].startswith("csd/")]
    # the LEGACY primary excludes nothing: it never holds a csd/ directory, a directory of that name there is an object
    legacy = B.baseline_of_primary(primary, holding="LEGACY")
    assert [o["path"] for o in legacy["objects"] if o["path"].startswith("csd/")]


# --- primary_backup.list_tree / _primary_excluded ---------------------------------------------------------------------------


def test_the_primary_listing_does_not_descend_into_csd(primary_and_backup, monkeypatch):
    primary, _ = primary_and_backup
    before = B.list_tree(primary, B._primary_excluded)
    _csd_tree(primary)
    listed, temporaries = B.list_tree(primary, B._primary_excluded)
    assert (listed, temporaries) == before and not [p for p in listed if p.startswith("csd/")]
    assert B._primary_excluded("csd/") and B._primary_excluded("csd/2026-12-16/store/x") and not B._primary_excluded("csd")
    assert not B._primary_excluded("preservation/csd/x") and not B._primary_excluded("csdx/y")
    assert B._primary_excluded("_migration/m/journal.jsonl") and B._primary_excluded(preservation_target.MARKER_NAME)   # the old rules stay
    visited = []
    real = B.os.scandir

    def watching(path):
        visited.append(str(path))
        return real(path)

    monkeypatch.setattr(B.os, "scandir", watching)
    B.list_tree(primary, B._primary_excluded)
    assert not [v for v in visited if "csd" in Path(v).parts]            # never even opened
    assert B._legacy_primary_excluded("csd/") is False and B._legacy_primary_excluded("_migration/x")


# --- primary_backup.run_incremental ------------------------------------------------------------------------------------------


def test_an_incremental_run_does_not_see_csd_files_as_new_changed_or_missing(primary_and_backup, tmp_path):
    primary, backup = primary_and_backup
    base = _full(primary, backup)
    receipt = B.read_receipt(backup)
    files = _csd_tree(primary)
    first = _incremental(primary, backup, tmp_path, "1")
    assert first["ok"] and first["counts"] == {"REUSED_EVIDENCE": base["files"]} and first["problems"] == []
    assert first["tree_sha256"] == receipt["tree_sha256"] and first["objects"] == base["files"]
    assert not (backup / "csd").exists()                                  # nothing of it is copied into the backup root
    # the retention of the preserve step rewrites and removes them: no systemic change, no MISSING_ON_PRIMARY, no FULL
    for path in files[:-1]:
        path.write_bytes(path.read_bytes() + b"+")                        # more than fixity_objects_per_run files with another size and mtime
    again = _incremental(primary, backup, tmp_path, "2")
    assert again["ok"] and again["problems"] == [] and again["counts"] == {"REUSED_EVIDENCE": base["files"]}
    import shutil

    shutil.rmtree(primary / "csd" / "2026-12-16")
    gone = _incremental(primary, backup, tmp_path, "3")
    assert gone["ok"] and gone["problems"] == [] and gone["tree_sha256"] == receipt["tree_sha256"]
    # contrast: the same files outside csd/ ARE new objects of the primary
    _put(primary, "preservation/raw/n1.bin", b"a new object")
    news = _incremental(primary, backup, tmp_path, "4")
    assert news["counts"].get(M.COPIED) == 1 and news["tree_sha256"] != receipt["tree_sha256"]


def test_a_full_run_from_the_cli_takes_a_baseline_without_csd(primary_and_backup, tmp_path):
    primary, backup = primary_and_backup
    _csd_tree(primary)
    spec = importlib.util.spec_from_file_location("preservation_backup_cli", Path(__file__).resolve().parents[1] / "scripts" / "preservation_backup.py")
    cli = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(cli)
    args = types.SimpleNamespace(workers=1, samples=2, holding="PRODUCTION")
    doc, ok = cli._full(args, primary, backup, None)
    assert ok and doc["verified_against_primary"] is True and doc["objects"] == len(M.baseline(primary)["objects"]) - len(_csd_tree(primary))
    assert not (backup / "csd").exists() and not [p for p in backup.rglob("*") if "csd" in p.parts]
