import sys
from collections import deque
from collections.abc import Callable, Hashable, Iterable, Iterator
from itertools import filterfalse, islice, pairwise
from typing import TypeVar

T = TypeVar("T")

if sys.version_info >= (3, 12):
    from itertools import batched as _batch
else:

    def _batch(source: Iterable[T], size: int, /) -> Iterator[tuple[T, ...]]:
        items = iter(source)
        while True:
            chunk_items = islice(items, size)
            batch = tuple(chunk_items)
            if not batch:
                break
            yield batch


def chunk(source: Iterable[T], size: int, /) -> Iterator[tuple[T, ...]]:
    """Yield groups of up to size items, including an incomplete final group."""
    if size < 1:
        raise ValueError("chunk size must be positive")
    return _batch(source, size)


def _windows(source: Iterable[T], size: int, /) -> Iterator[tuple[T, ...]]:
    items = iter(source)
    chunk = islice(items, size)
    window = deque(chunk, maxlen=size)
    if len(window) == size:
        yield tuple(window)
        for item in items:
            window.append(item)
            yield tuple(window)


def windowed(source: Iterable[T], size: int, /) -> Iterator[tuple[T, ...]]:
    """Yield only complete overlapping windows, advancing one item each time."""
    if size < 1:
        raise ValueError("window size must be positive")
    if size == 1:
        return zip(source)
    if size == 2:
        return pairwise(source)
    return _windows(source, size)


def unique(
    source: Iterable[T], /, *, key: Callable[[T], Hashable] | None = None
) -> Iterator[T]:
    """Yield the first item for each distinct hashable value or key."""
    seen: set[object] = set()
    if key is None:
        for item in filterfalse(seen.__contains__, source):
            seen.add(item)
            yield item
    else:
        for item in source:
            value = key(item)
            if value not in seen:
                seen.add(value)
                yield item
