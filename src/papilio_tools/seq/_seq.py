from __future__ import annotations

import builtins
from collections import deque
from collections.abc import Callable, Hashable, Iterable, Iterator
from functools import reduce
from itertools import (
    accumulate,
    chain,
    count,
    dropwhile,
    filterfalse,
    islice,
    takewhile,
)
from typing import Generic, TypeGuard, TypeVar, overload

from ._items import chunk, unique, windowed

T = TypeVar("T", covariant=True)
U = TypeVar("U")


def _present(item: U | None, /) -> TypeGuard[U]:
    return item is not None


class Seq(Generic[T]):
    """A lazy pipeline. Use seq.iter() to start with an ordinary iterable."""

    __slots__ = ("_start",)

    def __init__(self, start: Callable[[], Iterator[T]], /) -> None:
        self._start = start

    def __iter__(self) -> Iterator[T]:
        return self._start()

    def map(self, fn: Callable[[T], U], /) -> Seq[U]:
        return Seq(lambda: map(fn, self))

    @overload
    def filter(self, fn: Callable[[T], TypeGuard[U]], /) -> Seq[U]: ...

    @overload
    def filter(self, fn: Callable[[T], object], /) -> Seq[T]: ...

    def filter(self, fn: Callable[[T], object], /) -> Seq[object]:
        return Seq(lambda: filter(fn, self))

    def reject(self, fn: Callable[[T], object], /) -> Seq[T]:
        return Seq(lambda: filterfalse(fn, self))

    def compact(self: Seq[U | None]) -> Seq[U]:
        """Discard None without dropping falsey values."""
        return self.filter(_present)

    def flat_map(self, fn: Callable[[T], Iterable[U]], /) -> Seq[U]:
        def start() -> Iterator[U]:
            batches = map(fn, self)
            return chain.from_iterable(batches)

        return Seq(start)

    def flatten(self: Seq[Iterable[U]]) -> Seq[U]:
        return Seq(lambda: chain.from_iterable(self))

    def concat(self, *sources: Iterable[T]) -> Seq[T]:
        return Seq(lambda: chain(self, *sources))

    def zip(self, other: Iterable[U], /, *, strict: bool = False) -> Seq[tuple[T, U]]:
        return Seq(lambda: zip(self, other, strict=strict))

    def enumerate(self, start: int = 0) -> Seq[tuple[int, T]]:
        return Seq(lambda: enumerate(self, start))

    def take(self, count: int, /) -> Seq[T]:
        if count < 0:
            raise ValueError("take count must be nonnegative")
        return Seq(lambda: islice(self, count))

    def skip(self, count: int, /) -> Seq[T]:
        if count < 0:
            raise ValueError("skip count must be nonnegative")
        return Seq(lambda: islice(self, count, None))

    def take_while(self, fn: Callable[[T], object], /) -> Seq[T]:
        return Seq(lambda: takewhile(fn, self))

    def skip_while(self, fn: Callable[[T], object], /) -> Seq[T]:
        return Seq(lambda: dropwhile(fn, self))

    def chunk(self, size: int, /) -> Seq[tuple[T, ...]]:
        if size < 1:
            raise ValueError("chunk size must be positive")
        return Seq(lambda: chunk(self, size))

    def windowed(self, size: int, /) -> Seq[tuple[T, ...]]:
        if size < 1:
            raise ValueError("window size must be positive")
        return Seq(lambda: windowed(self, size))

    def unique(self, *, key: Callable[[T], Hashable] | None = None) -> Seq[T]:
        return Seq(lambda: unique(self, key=key))

    def scan(self, fn: Callable[[T, T], T], /) -> Seq[T]:
        """Yield running reductions, starting with the first item."""
        return Seq(lambda: accumulate(self, fn))

    @overload
    def first(self) -> T | None: ...

    @overload
    def first(self, default: U) -> T | U: ...

    def first(self, default: U | None = None) -> T | U | None:
        items = builtins.iter(self)
        return next(items, default)

    @overload
    def last(self) -> T | None: ...

    @overload
    def last(self, default: U) -> T | U: ...

    def last(self, default: U | None = None) -> T | U | None:
        tail = deque(self, maxlen=1)
        return tail[0] if tail else default

    def any(self) -> bool:
        return any(self)

    def all(self) -> bool:
        return all(self)

    def count(self) -> int:
        counter = count()
        # Zip advances the counter only after an item is read.
        pairs = zip(self, counter)
        deque(pairs, maxlen=0)
        return next(counter)

    def reduce(self, fn: Callable[[U, T], U], initial: U, /) -> U:
        return reduce(fn, self, initial)

    def to_list(self) -> list[T]:
        return list(self)

    def to_tuple(self) -> tuple[T, ...]:
        return tuple(self)


def iter(source: Iterable[T], /) -> Seq[T]:
    """Build a lazy pipeline with the same replayability as source."""
    return Seq(lambda: builtins.iter(source))
