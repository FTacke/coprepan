"""Logical column types of the scientific dataset (contract section 4) and their Arrow form.

One registered type per (table, column): ``bool``, ``int`` (int64), ``float`` (float64), ``str``, ``list_str`` or ``json`` (stored
as canonical JSON text, field metadata ``csd_type=json``). A value that does not fit is refused; a type is never widened silently.
``pyarrow`` is imported lazily: the rest of the package works without it.
"""

from __future__ import annotations

import json
from typing import Any, Iterable, Mapping, Sequence

TAGS = ("bool", "int", "float", "str", "list_str", "json")
INT64 = (-(2 ** 63), 2 ** 63 - 1)


class TypeRefused(ValueError):
    """A value that does not fit its registered type, or a type change that is not an explicit evolution."""


def tag_of(value: Any) -> str | None:
    """The narrowest tag that holds ``value`` exactly (``None`` for null)."""
    if value is None:
        return None
    if isinstance(value, bool):
        return "bool"
    if isinstance(value, int):
        return "int" if INT64[0] <= value <= INT64[1] else "json"
    if isinstance(value, float):
        return "float"
    if isinstance(value, str):
        return "str"
    if isinstance(value, list) and all(isinstance(v, str) for v in value):
        return "list_str"
    return "json"


def merge(a: str | None, b: str | None) -> str | None:
    """Two observations of one column: equal, one null, or else ``json`` (only while surveying, never after registration)."""
    if a is None or a == b:
        return b
    if b is None:
        return a
    return "json"


def fits(tag: str, value: Any) -> bool:
    if value is None or tag == "json":
        return True
    return tag_of(value) == tag


def survey(rows: Iterable[Mapping[str, Any]], columns: Sequence[str]) -> dict[str, str | None]:
    out: dict[str, str | None] = {c: None for c in columns}
    for row in rows:
        for c in columns:
            out[c] = merge(out[c], tag_of(row.get(c)))
    return out


def arrow_type(tag: str | None):
    import pyarrow as pa

    return {"bool": pa.bool_(), "int": pa.int64(), "float": pa.float64(), "str": pa.string(), "list_str": pa.list_(pa.string()),
            "json": pa.string(), None: pa.string()}[tag]


def encode_column(name: str, tag: str | None, values: list[Any]) -> list[Any]:
    """Values ready for Arrow: JSON as canonical text; every other value checked against its tag."""
    if tag in ("json", None):
        if tag is None and any(v is not None for v in values):
            raise TypeRefused(f"column {name!r} is registered all-null and got a value: register its type first")
        # key order kept as delivered (a source's serialisation may depend on it); the digest is order-free (canonical)
        return [None if v is None else json.dumps(v, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
                for v in values]
    for v in values:
        if not fits(tag, v):
            raise TypeRefused(f"column {name!r}: {str(v)[:80]!r} does not fit its registered type {tag}")
    return values


def decode_column(tag: str | None, values: list[Any]) -> list[Any]:
    if tag in ("json", None):
        return [None if v is None else json.loads(v) for v in values]
    return values


def field(name: str, tag: str | None):
    import pyarrow as pa

    return pa.field(name, arrow_type(tag), metadata={b"csd_type": (tag or "json").encode()})


__all__ = ["TAGS", "TypeRefused", "tag_of", "merge", "fits", "survey", "arrow_type", "encode_column", "decode_column", "field"]
