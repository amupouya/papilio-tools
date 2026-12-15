from __future__ import annotations

import builtins
from collections.abc import Iterator
from itertools import repeat as repeats
from sys import maxsize
from typing import Never, Protocol, Self, TypeVar

from papilio_tools.seq import Seq

from ._query import Query

T = TypeVar("T")


class Additive(Protocol):
    def __add__(self, other: Self, /) -> Self: ...


class OrderedNumber(Additive, Protocol):
    def __sub__(self, other: Self, /) -> Self: ...

    def __lt__(self, other: Self, /) -> bool: ...


A = TypeVar("A", bound=Additive)
N = TypeVar("N", bound=OrderedNumber)


def empty() -> Query[Never]:
    """Return a replayable empty query."""
    source: tuple[Never, ...] = ()
    return Query(source)


def range(start: int, count: int, /) -> Query[int]:
    """Generate count consecutive integers starting at start."""
    if count < 0:
        raise ValueError("range count must be nonnegative")
    source = builtins.range(start, start + count)
    return Query(source, measure=lambda: count)


def repeat(value: T, count: int, /) -> Query[T]:
    if count < 0:
        raise ValueError("repeat count must be nonnegative")

    def start() -> Iterator[T]:
        # itertools.repeat takes a platform-sized count.
        if count <= maxsize:
            yield from repeats(value, count)
        else:
            for _ in builtins.range(count):
                yield value

    sequence = Seq(start)
    return Query(sequence, measure=lambda: count)


def infinite_sequence(start: A, step: A, /) -> Query[A]:
    def gen() -> Iterator[A]:
        current = start
        while True:
            yield current
            current = current + step

    sequence = Seq(gen)
    return Query(sequence)


def sequence(start: N, end: N, step: N, /) -> Query[N]:
    """Advance by step without passing end. Include end when reached."""
    if any(value != value for value in (start, end, step)):
        raise ValueError("sequence arguments must not be NaN")
    if start == end:
        return repeat(start, 1)
    zero = step - step
    if zero != zero or step == zero or (start < end) != (zero < step):
        raise ValueError("step must move toward the end")
    ascending = start < end

    def gen() -> Iterator[N]:
        current = start
        while True:
            yield current
            if current == end:
                return
            following = current + step
            if ascending:
                if not current < following or end < following:
                    return
            elif not following < current or following < end:
                return
            current = following

    sequence = Seq(gen)
    return Query(sequence)
