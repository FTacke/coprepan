"""The operator's two calls (csd_press releases / package --release): read only on the backup, atomic, verified."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

pytest.importorskip("pyarrow")
pytest.importorskip("duckdb")

from test_csd_store import build, doc  # noqa: E402

from coprepan.csd import archive, backup, distribution, release as R  # noqa: E402

REPOSITORY = Path(__file__).resolve().parents[1]


def _backed_up_release(tmp_path: Path):
    store, spec, *_ = build(tmp_path / "s", [doc(1), doc(2), doc(3, country="mx")], groups={"run-1": [{"fetch_id": "f1", "state": "DONE"}]})
    R.freeze_release(store, spec, from_state="s1", release_id="t-2026.001", without_layers=["meta"], decision={"id": "D-1", "by": "x", "at": "2026-12-24"})
    broot = tmp_path / "d_backup" / "csd"
    broot.parent.mkdir()
    assert backup.run_backup(store.root, broot, keep=7, today="2026-12-17")["outcome"] == "COPIED"
    return store, broot


def _files(root: Path) -> dict[str, tuple[int, int]]:
    return {str(p.relative_to(root)): (p.stat().st_size, p.stat().st_mtime_ns) for p in root.rglob("*") if p.is_file()}


def test_the_releases_of_the_backup_and_a_verified_package_of_one_without_writing_into_the_backup(tmp_path):
    _store, broot = _backed_up_release(tmp_path)
    before = _files(broot)
    listed = distribution.releases(broot)
    assert [r["release_id"] for r in listed] == ["t-2026.001"]
    one = listed[0]
    assert one["documents"] == 3 and one["manifest_as_recorded"] is True and one["frozen_utc"]
    assert one["backup"]["date"] == "2026-12-17" and one["backup"]["release_state_verified"] is True and one["backup"]["copy_id"]
    out = tmp_path / "work" / "t-2026.001"
    result = distribution.package_release(broot, "t-2026.001", out, repository=REPOSITORY)
    assert result == {"ok": True, "release_id": "t-2026.001", "package": str(out), "problems": [],
                      "bag_manifest_sha256": distribution.sha256_file(out / "manifest-sha256.txt")}
    assert sorted(p.name for p in out.parent.iterdir()) == ["t-2026.001"]          # no partial, no copy state left beside it
    assert archive.verify_package(out)["ok"] is True
    assert _files(broot) == before
    again = distribution.package_release(broot, "t-2026.001", out, repository=REPOSITORY)
    assert again["ok"] is False and "written once" in again["problems"][0]


def test_an_unknown_release_and_a_failed_verification_leave_nothing_under_the_final_name(tmp_path, monkeypatch):
    _store, broot = _backed_up_release(tmp_path)
    out = tmp_path / "work" / "p"
    missing = distribution.package_release(broot, "t-2026.009", out, repository=REPOSITORY)
    assert missing["ok"] is False and "no verified BACKUP copy" in missing["problems"][0] and not out.parent.exists()
    monkeypatch.setattr(archive, "verify_package", lambda *a, **k: {"ok": False, "problems": ["broken on purpose"]})
    failed = distribution.package_release(broot, "t-2026.001", out, repository=REPOSITORY)
    assert failed["ok"] is False and failed["problems"] == ["broken on purpose"] and failed["package"] is None
    assert list(out.parent.iterdir()) == []


def test_the_command_line_prints_one_json_line(tmp_path, capsys):
    import importlib.util

    _store, broot = _backed_up_release(tmp_path)
    spec = importlib.util.spec_from_file_location("csd_press_cli_distribution", REPOSITORY / "scripts" / "csd_press.py")
    cli = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(cli)
    assert cli.main(["releases", "--backup-root", str(broot), "--json"]) == 0
    assert json.loads(capsys.readouterr().out.strip().splitlines()[-1])["releases"][0]["release_id"] == "t-2026.001"
    code = cli.main(["package", "--release", "t-2026.001", "--backup-root", str(broot), "--out", str(tmp_path / "w" / "pkg")])
    assert code == 0 and json.loads(capsys.readouterr().out.strip().splitlines()[-1])["ok"] is True
