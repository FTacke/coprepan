"""A few reading threads with the results in the order of the input.

For passes that read many independent files or catalogues (CSD headers and parts tables, the full audit's packs and layer
slots): the files are read and hashed side by side, and everything the caller sees -- values, problem lists, the first refusal
-- is what a plain loop over the same items would have produced. For reading only: ``function`` must not write."""

from __future__ import annotations

from collections import deque
from concurrent.futures import ThreadPoolExecutor
from itertools import islice
from typing import Any, Callable, Iterator, Sequence

READ_WORKERS = 4


def ordered_map(function: Callable[[Any], Any], items: Sequence[Any], *, workers: int = READ_WORKERS) -> Iterator[Any]:
    """``function(item)`` for every item, **in the order of the items**, computed by ``workers`` threads with at most
    ``2 * workers`` of them ahead of the caller. An exception is raised when its item is reached, so the first failure reported
    is the first in order, whatever the threads did."""
    if workers <= 1 or len(items) <= 1:
        for item in items:
            yield function(item)
        return
    with ThreadPoolExecutor(max_workers=workers) as pool:
        rest = iter(items)
        ahead = deque(pool.submit(function, item) for item in islice(rest, 2 * workers))
        while ahead:
            yield ahead.popleft().result()
            ahead.extend(pool.submit(function, item) for item in islice(rest, 1))


__all__ = ["READ_WORKERS", "ordered_map"]
