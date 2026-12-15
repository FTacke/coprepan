"""Identities of ``crosscorpus-scientific-dataset/v1`` (contract section 3) -- CO.PRE.PAN's own implementation.

Written from the contract text (draft revision 3, CO.RA.PAN commit a1110a2fa, vendored in ``contracts/crosscorpus-scientific-dataset-v1``)
and checked against its conformance vectors (``tests/test_csd_vectors.py``). No code of the CO.RA.PAN prototype is imported or
copied. Standard library only.
"""

from __future__ import annotations

import hashlib
import json
import re
from typing import Any, Iterable, Mapping, Sequence

PART_PREFIX = "csd-part/v1"
BOUND_PREFIX = "csd-bound-part/v1"
PART_ID_LENGTH = 40


def canonical(value: Any) -> str:
    """Section 3.1: keys sorted, separators ``,`` and ``:``, non-ASCII unescaped, NaN and Infinity refused."""
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


class DigestBuilder:
    """Section 3.2, incrementally: the header, then one line per row. ``rows`` counts what went in."""

    def __init__(self, document_id: str, layer: str, columns: Sequence[str]):
        if not isinstance(document_id, str) or not document_id:
            raise ValueError("a part needs a document id")
        self.columns = sorted(columns)
        if "document_id" in self.columns:
            raise ValueError("document_id is not a column of a part (section 3.2)")
        self._h = hashlib.sha256()
        self._h.update(f"{PART_PREFIX}\n{document_id}\n{layer}\n{canonical(self.columns)}\n".encode("utf-8"))
        self.rows = 0

    def add(self, row: Mapping[str, Any]) -> None:
        self._h.update(canonical([row.get(c) for c in self.columns]).encode("utf-8"))
        self._h.update(b"\n")
        self.rows += 1

    def hexdigest(self) -> str:
        return self._h.hexdigest()


def content_digest(document_id: str, layer: str, columns: Sequence[str], rows: Iterable[Mapping[str, Any]]) -> str:
    builder = DigestBuilder(document_id, layer, columns)
    for row in rows:
        builder.add(row)
    return builder.hexdigest()


def bound_part_id(content_digest_value: str, binds: Mapping[str, Any], anchor_part_id: str | None) -> str:
    """Section 3.3: the part's identity under its binding (version, status, pins, document-level readings, base part)."""
    if "layer_version" not in binds or "status" not in binds:
        raise ValueError("binds need layer_version and status (section 3.3)")
    text = f"{BOUND_PREFIX}|{content_digest_value}|{canonical(dict(binds))}|{anchor_part_id or ''}"
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:PART_ID_LENGTH]


def membership_sha256(document_ids: Sequence[str]) -> str:
    """Section 7 (revision 3): SHA-256 of the canonical JSON of the document ids in reading order."""
    return sha256_bytes(canonical(list(document_ids)).encode("utf-8"))


def types_sha256(types: Mapping[str, Mapping[str, str]]) -> str:
    """Section 7 (revision 3): SHA-256 of the canonical JSON of the bound types ``{table: {column: type}}``."""
    return sha256_bytes(canonical({t: dict(c) for t, c in types.items()}).encode("utf-8"))


def catalogue_entry_problems(entry: Mapping[str, Any]) -> list[str]:
    """Section 5 (revision 3): an entry is valid only if ``part_id = bound_part_id(content_digest, binds, anchor)``."""
    if not entry.get("content_digest"):
        return ["catalogue entry without content_digest (pre-revision-3 entries key evidence on the part id)"]
    try:
        expected = bound_part_id(entry["content_digest"], entry["binds"], entry.get("anchor"))
    except (KeyError, ValueError) as error:
        return [f"catalogue entry: {error}"]
    return [] if expected == entry.get("part_id") else [f"catalogue entry {entry.get('part_id')}: part id is not the bound id of its content"]


def line_sha256(line: bytes) -> str:
    """Section 6: the hash of a registry line, without its newline."""
    return sha256_bytes(line.rstrip(b"\r\n"))


def registry_head_problems(epochs: Sequence[Sequence[bytes]], head: Mapping[str, Any]) -> list[str]:
    """Section 6.4 (revision 3): ``head`` is a state of the registry whose epoch files are ``epochs`` (lines without newlines) iff
    every epoch up to the head's own is an unbroken chain, every opening names the true sealed head, and the head's line exists
    and hashes as recorded."""
    epoch, lines = int(head["epoch"]), int(head["lines"])
    if epoch < 0 or epoch >= len(epochs):
        return [f"registry head: epoch {epoch} does not exist"]
    previous_seal: dict[str, Any] | None = None
    for k in range(epoch + 1):
        prev = None
        for i, raw in enumerate(epochs[k], 1):
            try:
                event = json.loads(raw)
            except ValueError:
                return [f"registry epoch {k} line {i}: not JSON"]
            if event.get("previous_line_sha256") != prev:
                return [f"registry epoch {k} line {i}: chain broken"]
            if i == 1 and k > 0:
                if event.get("event") != "EPOCH_OPEN" or event.get("epoch") != k or event.get("sealed_head") != previous_seal:
                    return [f"registry epoch {k}: the opening does not name the sealed head of epoch {k - 1}"]
            prev = line_sha256(raw)
        if k < epoch:
            last = json.loads(epochs[k][-1]) if epochs[k] else {}
            if last.get("event") != "SEAL" or last.get("epoch") != k:
                return [f"registry epoch {k}: not sealed"]
            previous_seal = {"epoch": k, "lines": len(epochs[k]), "last_line_sha256": prev}
    if lines < 1 or lines > len(epochs[epoch]):
        return [f"registry head: epoch {epoch} has {len(epochs[epoch])} lines, not {lines}"]
    if line_sha256(epochs[epoch][lines - 1]) != head.get("last_line_sha256"):
        return ["registry head: the line does not hash as recorded"]
    return []


_EPOCH_NAME = re.compile(r"epoch-([0-9]+)\.jsonl")


def epoch_names(names: Iterable[str]) -> tuple[list[str], list[str]]:
    """Section 6.4 (text 4.0, R4.10): the sealed epoch files of a registry, ``epoch-<kkkk>.jsonl`` (``k`` zero-padded to 4
    digits; an unpadded name is accepted), put in epoch order by the parsed ``k``, never by name. A name that is not an epoch
    number, a ``k`` given twice, or epochs that do not run 0..n without a gap fail closed. Returns the names in epoch order and
    the problems."""
    by_k: dict[int, list[str]] = {}
    problems: list[str] = []
    for name in sorted(names):
        m = _EPOCH_NAME.fullmatch(name)
        if m is None:
            problems.append(f"{name}: not an epoch file name")
            continue
        by_k.setdefault(int(m.group(1)), []).append(name)
    problems += [f"epoch {k} given twice ({', '.join(v)})" for k, v in sorted(by_k.items()) if len(v) > 1]
    if by_k and sorted(by_k) != list(range(max(by_k) + 1)):
        problems.append(f"epochs are not 0..{max(by_k)} without a gap")
    return [v[0] for _k, v in sorted(by_k.items())], problems


def epoch_files(directory) -> tuple[list[Any], list[str]]:
    """:func:`epoch_names` over a directory: the files in epoch order, and the problems."""
    if not directory.is_dir():
        return [], []
    names, problems = epoch_names(p.name for p in directory.glob("epoch-*.jsonl"))
    return [directory / n for n in names], problems


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path, block: int = 1 << 20) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(block), b""):
            h.update(chunk)
    return h.hexdigest()


__all__ = ["canonical", "content_digest", "DigestBuilder", "bound_part_id", "membership_sha256", "types_sha256",
           "catalogue_entry_problems", "line_sha256", "registry_head_problems", "epoch_names", "epoch_files", "sha256_bytes",
           "sha256_file", "PART_ID_LENGTH"]
