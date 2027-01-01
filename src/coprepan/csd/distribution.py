"""What an operator tool needs to hand a release over: which releases a verified BACKUP copy holds, and a verified package of one.

Read only on the backup root: no copy state, evidence or record is written there. Nothing here runs by itself, and nothing
keeps built packages: whether an earlier package is reused is the caller's decision (two builds of one release are not
byte-identical: catalogue headers, the registry, STORE.json and the package's derivation carry the time of the build).
"""

from __future__ import annotations

import json
import os
import shutil
import stat
from pathlib import Path
from typing import Any

from . import archive, backup, release as R, spec as S
from .identity import sha256_file
from .store import Store, StoreError

CONTRACT_DIR = "contracts/crosscorpus-scientific-dataset-v1"


def _copies(backup_root: Path) -> list[tuple[str, dict[str, Any], Path]]:
    """``(name, record, store directory)`` of every verified BACKUP copy: the lasting one first, then dated ones that still exist."""
    if not backup_root.is_dir():
        raise StoreError(f"{backup_root} is no directory: no backup root")
    out = []
    for date in backup.verified_names(backup_root):
        record = backup.read_record(backup_root / date)
        if record:
            out.append((date, record, backup_root / date / backup.COPY_DIR))
    return out


def _remove(path: Path) -> None:
    """Delete a directory this module built; sealed files of a store are read-only and are made writable first."""
    for directory, _dirs, files in os.walk(path):
        for name in files:
            os.chmod(os.path.join(directory, name), stat.S_IWRITE | stat.S_IREAD)
    shutil.rmtree(path)


def releases(backup_root: Path | str) -> list[dict[str, Any]]:
    """Every release held by a verified copy, each with the newest copy that holds it and whether that copy verified the
    release's own state. Small files only (registry, manifests, records)."""
    found: dict[str, dict[str, Any]] = {}
    for date, record, copy in _copies(Path(backup_root)):
        store = Store(copy)
        for release_id, recorded in R.recorded_manifests(store).items():
            if release_id in found:
                continue
            manifest = store.release_dir(release_id) / "CSD_RELEASE.json"
            if not manifest.is_file():
                continue
            doc = json.loads(manifest.read_text(encoding="utf-8"))
            if doc.get("freeze_kind") != "release":          # the registry records every freeze, working states too
                continue
            state = (record.get("verified") or {}).get(release_id) or {}
            found[release_id] = {
                "release_id": release_id, "frozen_utc": doc.get("frozen_utc"), "release_manifest_sha256": sha256_file(manifest),
                "manifest_as_recorded": sha256_file(manifest) == recorded, "documents": doc.get("documents"),
                "backup": {"store": str(copy), "copy_id": record.get("copy_id"), "date": date, "release_state_verified": state.get("ok") is True},
            }
    return sorted(found.values(), key=lambda r: (str(r["frozen_utc"]), r["release_id"]))


def package_release(backup_root: Path | str, release_id: str, out: Path | str, *, repository: Path) -> dict[str, Any]:
    """Build the whole release (corpus-scoped tables included, internal) from the newest verified copy that holds it and verified
    it, and verify the package. It is built beside ``out`` and takes that name only when the verification passed."""
    out = Path(out).absolute()
    result: dict[str, Any] = {"ok": False, "release_id": release_id, "package": None, "bag_manifest_sha256": None, "problems": []}
    if out.exists():
        result["problems"] = [f"{out} exists; a package is written once"]
        return result
    chosen = next((r for r in releases(backup_root) if r["release_id"] == release_id), None)
    if chosen is None:
        result["problems"] = [f"no verified BACKUP copy holds the release {release_id}"]
        return result
    if not (chosen["backup"]["release_state_verified"] and chosen["manifest_as_recorded"]):
        result["problems"] = [f"the newest copy holding {release_id} ({chosen['backup']['date']}) did not verify it"]
        return result
    partial = out.with_name(out.name + ".partial")
    source_state = out.with_name(f".{out.name}.source-copy-state")
    building_state = out.with_name(f".{partial.name}.packaging-copy-state")
    checking_state = out.with_name(f".{partial.name}.verify-copy-state")
    for path in (partial, source_state, building_state, checking_state):
        if path.exists():
            result["problems"] = [f"{path} is left from an earlier call; a person removes it"]
            return result
    out.parent.mkdir(parents=True, exist_ok=True)
    try:
        store = Store(chosen["backup"]["store"], copy_state=source_state)
        spec = S.load(json.loads((store.release_dir(release_id) / "CORPUS_SPEC.json").read_text(encoding="utf-8")))
        archive.package(store, spec, release_id, partial, cleared=None, external=False, contract_dir=Path(repository) / CONTRACT_DIR,
                        include_corpus_scoped=True)
        check = archive.verify_package(partial)
        if not check["ok"]:
            result["problems"] = [str(p) for p in check.get("problems", [])][:20] or ["the package verification failed"]
        else:
            partial.replace(out)
            result.update(ok=True, package=str(out), bag_manifest_sha256=sha256_file(out / "manifest-sha256.txt"))
    except (OSError, StoreError, ValueError) as error:
        result["problems"] = [f"{type(error).__name__}: {str(error)[:500]}"]
    finally:
        for path in (partial, source_state, building_state, checking_state):     # only what this call created (checked above)
            if path.exists():
                _remove(path)
    return result
