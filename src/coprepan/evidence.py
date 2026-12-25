"""The chained evidence tables of a workspace, and the heads that anchor them (decision CPD-0010).

A chain authenticates every row by the row after it. The newest row has no successor, so
until the next append it is vouched for by nothing. When a run closes, the **head** of every
chained table — how many rows it held and the hash of the last line — is written into the run's
result. A later reader can then check that the row at that position is still the row that was
there: from a clean close on, every row of every chained table is covered.

Not covered, and said so: rows appended after the last closed run, until the next append or close.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Iterable, Mapping

from .canonical import sha256_bytes

LEDGER = "ledgers/preservation.jsonl"


def chained_tables() -> dict[str, str]:
    """The chained primary-evidence tables, by path in the workspace, with the schema of each.
    (The ledger is chained too, in its own record format.)
    """
    from . import admission, candidate_filter, discovery, http_acquisition
    return {"requests/requests.jsonl": http_acquisition.REQUEST_LOG_SCHEMA, "discovery/inputs.jsonl": discovery.INPUT_SCHEMA,
            "discovery/events.jsonl": discovery.EVENT_SCHEMA, "discovery/qualifications.jsonl": candidate_filter.QUALIFICATION_SCHEMA,
            "admission/labels.jsonl": admission.LABEL_SCHEMA}


def _tail(path: Path) -> tuple[int, bytes]:
    """``(complete lines, the last of them with its newline)`` of one table, read as a stream that holds one line."""
    count, last = 0, b""
    with open(path, "rb", buffering=1 << 20) as handle:
        for line in handle:
            if not line.endswith(b"\n"):        # an incomplete last line is not a row
                break
            count, last = count + 1, line
    return count, last


def heads(workspace_root: Path) -> dict[str, dict[str, Any]]:
    """``{path: {"rows": n, "head_sha256": hash of the last complete line}}`` of every chained
    table that exists and is not empty. Reads the files; verifies nothing. Called at every close of a run, so the tables are
    streamed, not loaded (they are gigabytes).
    """
    out = {}
    for relative in (*chained_tables(), LEDGER):
        path = Path(workspace_root) / relative
        if path.exists():
            count, last = _tail(path)
            if count:
                out[relative] = {"rows": count, "head_sha256": sha256_bytes(last)}
    return out


def _scan(path: Path, wanted: set[Any]) -> tuple[int, dict[int, str]]:
    """``(complete lines, {row number: hash of that line with its newline})`` of one table, read once as a stream."""
    count, found = 0, {}
    if path.exists():
        with open(path, "rb", buffering=1 << 20) as handle:
            for line in handle:
                if not line.endswith(b"\n"):        # an incomplete last line is not a row
                    break
                count += 1
                if count in wanted:
                    found[count] = sha256_bytes(line)
    return count, found


class HeadCheck:
    """The heads recorded by **many** closed runs, held against the tables with one streaming read per table.

    The row numbers every run recorded are collected first, so that a table is read once for all of them and its rows are never
    held in memory. A full audit that called :func:`mismatches` run by run read every table once **per run** (219 runs, 2026-12-25:
    810 GB for one audit). The answers per run are those of :func:`mismatches`, which is this check over one record.
    """

    def __init__(self, workspace_root: Path, records: Iterable[Mapping[str, Mapping[str, Any]]]) -> None:
        self.root = Path(workspace_root)
        self._wanted: dict[str, set[Any]] = {}
        self._tables: dict[str, tuple[int, dict[int, str]]] = {}
        for recorded in records:
            try:
                for relative, head in recorded.items():
                    self._wanted.setdefault(relative, set()).add(head["rows"])
            except (AttributeError, KeyError, TypeError):
                pass                                # a record that is not one: mismatches() refuses it for its own run

    def _table(self, relative: str, row: Any = None) -> tuple[int, dict[int, str]]:
        held = self._tables.get(relative)
        if held is None or (row is not None and row not in held[1]):
            wanted = self._wanted.setdefault(relative, set())
            if row is not None:
                wanted.add(row)
            held = self._tables[relative] = _scan(self.root / relative, wanted)      # an OSError is not remembered
        return held

    def mismatches(self, recorded: Mapping[str, Mapping[str, Any]]) -> list[str]:
        problems = []
        for relative, head in sorted(recorded.items()):
            count, found = self._table(relative)
            rows = head["rows"]
            if count < rows:
                problems.append(f"{relative}: {count} rows, {rows} were recorded")
                continue
            number = rows if rows >= 1 else count + rows     # a recorded 0 names the last row, as list indexing does
            if number < 1:
                raise IndexError(f"{relative}: no row {rows}")
            if number not in found:
                count, found = self._table(relative, number)
            if found.get(number) != head["head_sha256"]:
                problems.append(f"{relative}: row {rows} is not the row that was recorded")
        return problems


def mismatches(workspace_root: Path, recorded: Mapping[str, Mapping[str, Any]]) -> list[str]:
    """Where the tables no longer hold what was recorded at a close: a table shorter than it was,
    or whose row at the recorded position is another row.
    """
    return HeadCheck(workspace_root, [recorded]).mismatches(recorded)
