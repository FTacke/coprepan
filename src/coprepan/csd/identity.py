"""Identities of ``crosscorpus-scientific-dataset/v1`` (contract section 3) -- CO.PRE.PAN's own implementation.

Written from the contract text (draft revision 2, CO.RA.PAN commit 11d6b4dd5, vendored in ``contracts/crosscorpus-scientific-dataset-v1``)
and checked against its conformance vectors (``tests/test_csd_vectors.py``). No code of the CO.RA.PAN prototype is imported or
copied. Standard library only.
"""

from __future__ import annotations

import hashlib
import json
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


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path, block: int = 1 << 20) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(block), b""):
            h.update(chunk)
    return h.hexdigest()


__all__ = ["canonical", "content_digest", "DigestBuilder", "bound_part_id", "sha256_bytes", "sha256_file", "PART_ID_LENGTH"]
