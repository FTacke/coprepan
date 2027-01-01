"""CPD-0089, AGENTS.md §6: no code makes a full copy of the CSD store as a backup, and no command thins copies.

``copy_store`` is the restore and relocation tool: only its own module and the ``copy-store`` command call it. New code that needs a
protection copy supplements the lasting copy (``csd/lasting.py``).
"""

from __future__ import annotations

import ast
import re
from pathlib import Path

REPOSITORY = Path(__file__).resolve().parents[1]
MAY_CALL_COPY_STORE = {"src/coprepan/csd/copying.py": 0, "scripts/csd_press.py": 1}


def _sources():
    for top in ("src", "scripts"):
        for path in sorted((REPOSITORY / top).rglob("*.py")):
            yield path.relative_to(REPOSITORY).as_posix(), ast.parse(path.read_text(encoding="utf-8-sig"))


def _called(node: ast.Call) -> str:
    return node.func.attr if isinstance(node.func, ast.Attribute) else getattr(node.func, "id", "")


def test_only_the_restore_command_copies_a_whole_store():
    found: dict[str, int] = {}
    for rel, tree in _sources():
        n = sum(1 for node in ast.walk(tree) if isinstance(node, ast.Call) and _called(node) == "copy_store")
        # an import under another name would hide a call
        assert not any(a.name == "copy_store" and a.asname for node in ast.walk(tree) if isinstance(node, ast.ImportFrom)
                       for a in node.names), rel
        if n:
            found[rel] = n
    assert found == {k: v for k, v in MAY_CALL_COPY_STORE.items() if v}, \
        f"a store is copied in full outside the restore command (CPD-0089: supplement the lasting copy instead): {found}"


def test_no_csd_module_copies_a_directory_tree():
    found = [rel for rel, tree in _sources() if rel.startswith("src/coprepan/csd/")
             for node in ast.walk(tree) if isinstance(node, ast.Call) and _called(node) == "copytree"]
    assert found == []


def test_the_backup_and_preservation_commands_have_no_date_or_retention_option():
    text = (REPOSITORY / "scripts" / "csd_press.py").read_text(encoding="utf-8")
    assert not re.findall(r'add_argument\("--(?:keep|keep-daily|keep-weekly|date)"[^\n]*help="[^"]*cop', text)
    tree = ast.parse(text)
    parsers: dict[str, str] = {}
    options: dict[str, set[str]] = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign) and isinstance(node.value, ast.Call) and _called(node.value) == "add_parser":
            parsers[node.lineno] = node.value.args[0].value
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and _called(node) == "add_argument" and isinstance(node.args[0], ast.Constant):
            before = [line for line in parsers if line <= node.lineno]
            if before:
                options.setdefault(parsers[max(before)], set()).add(node.args[0].value)
    for command in ("backup", "preserve"):
        assert options[command] and not options[command] & {"--keep", "--keep-daily", "--keep-weekly", "--date"}, command
    assert not {"backup-retention", "backup-coverage"} & set(parsers.values())


def test_the_registered_tasks_name_no_removed_option():
    text = (REPOSITORY / "scripts" / "install_csd_tasks.ps1").read_text(encoding="utf-8")
    assert not re.findall(r"--(?:keep|keep-daily|keep-weekly|date)(?![-\w])", "\n".join(line for line in text.splitlines() if "Args =" in line))
