from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass
from enum import IntEnum
from functools import cache
from importlib import import_module
from struct import calcsize
from typing import Generic, Literal, Protocol, TypeVar, cast

T = TypeVar("T", covariant=True)
U = TypeVar("U")
Op = tuple[Literal["distinct", "order"], bool]
ColumnSpec = tuple[int, bytes, bytes | None, bytes | None]


ROW_FORMAT: Literal["I", "Q"] = "Q" if calcsize("P") == 8 else "I"


class SetOp(IntEnum):
    UNION = 1
    INTERSECT = 2
    EXCEPT = 3


class JoinOp(IntEnum):
    INNER = 0
    LEFT = 1
    FULL = 2


class Core(Protocol):
    def accepts(self, view: object, /) -> bool: ...

    def order(
        self, view: object, rows: memoryview | None, reverse: bool, /
    ) -> bytes: ...

    def distinct(self, view: object, rows: memoryview | None, /) -> bytes: ...

    def groups(self, view: object, rows: memoryview | None, /) -> list[bytes]: ...

    def sum(self, view: object, rows: memoryview | None, /) -> int: ...

    def set(
        self,
        lview: object,
        lrows: memoryview | None,
        rview: object,
        rrows: memoryview | None,
        op: int,
        /,
    ) -> tuple[bytes, bytes]: ...

    def join_open(
        self,
        lview: object,
        lrows: memoryview | None,
        rview: object,
        rrows: memoryview | None,
        op: int,
        /,
    ) -> object: ...

    def join_next(self, cursor: object, /) -> tuple[int, int] | None: ...

    def join_prepared(
        self,
        left: object,
        lrows: memoryview | None,
        right: object,
        rrows: memoryview | None,
        op: int,
        match_nulls: bool,
        /,
    ) -> object: ...

    def prepare_keys(self, size: int, columns: tuple[ColumnSpec, ...], /) -> object: ...

    def prepared_order(
        self, rules: tuple[tuple[object, bool], ...], rows: memoryview | None, /
    ) -> bytes: ...

    def prepared_group(
        self, key: object, rows: memoryview | None, /
    ) -> list[bytes]: ...

    def prepared_distinct(self, key: object, rows: memoryview | None, /) -> bytes: ...

    def prepared_count(
        self, key: object, rows: memoryview | None, /
    ) -> list[tuple[int, int]]: ...

    def prepared_extreme(
        self, key: object, rows: memoryview | None, maximum: bool, /
    ) -> int | None: ...

    def set_prepared(
        self,
        left: object,
        lrows: memoryview | None,
        right: object,
        rrows: memoryview | None,
        op: int,
        /,
    ) -> tuple[bytes, bytes]: ...


@cache
def load() -> Core | None:
    try:
        # The optional companion contains only a CPython extension.
        module = import_module("_papilio_wings_native")
    except ModuleNotFoundError as error:
        if error.name != "_papilio_wings_native":
            raise
        return None
    return cast(Core, module)


@dataclass(frozen=True, slots=True)
class Packed(Generic[T]):
    view: memoryview[T]
    core: Core
    ops: tuple[Op, ...] = ()

    def __iter__(self) -> Iterator[T]:
        rows = self.rows()
        if rows is None:
            size = len(self.view)
            positions = range(size)
        else:
            positions = rows
        return map(self.view.__getitem__, positions)

    def rows(self) -> memoryview | None:
        rows: memoryview | None = None
        for op, descending in self.ops:
            if op == "order":
                data = self.core.order(self.view, rows, descending)
            else:
                data = self.core.distinct(self.view, rows)
            rows = memoryview(data).cast(ROW_FORMAT)
        return rows

    def add(self, op: Op) -> Packed[T]:
        return Packed(self.view, self.core, (*self.ops, op))

    def groups(self) -> Iterator[tuple[T, tuple[T, ...]]]:
        rows = self.rows()
        for group in self.core.groups(self.view, rows):
            indices = memoryview(group).cast(ROW_FORMAT)
            key = self.view[indices[0]]
            selected = map(self.view.__getitem__, indices)
            yield (key, tuple(selected))

    def sum(self) -> int:
        rows = self.rows()
        return self.core.sum(self.view, rows)

    def compatible(self, other: Packed[object], /) -> bool:
        return (self.view.format in {"q", "l"}) == (other.view.format in {"q", "l"})

    def combine(self, other: Packed[U], op: SetOp, /) -> Iterator[T | U]:
        rows = self.rows()
        other_rows = other.rows()
        data, sides = self.core.set(self.view, rows, other.view, other_rows, op)
        positions = memoryview(data).cast(ROW_FORMAT)
        for position, right in zip(positions, sides, strict=True):
            yield other.view[position] if right else self.view[position]

    def join(
        self, other: Packed[U], op: JoinOp, /
    ) -> Iterator[tuple[T | None, U | None]]:
        rows = self.rows()
        other_rows = other.rows()
        cursor = self.core.join_open(self.view, rows, other.view, other_rows, op)
        while (match := self.core.join_next(cursor)) is not None:
            left, right = match
            yield (
                self.view[left] if left >= 0 else None,
                other.view[right] if right >= 0 else None,
            )


def prepare(view: memoryview[T]) -> Packed[T] | None:
    if view.ndim != 1 or view.itemsize != 8 or not view.c_contiguous:
        return None
    if view.format not in {"q", "Q", "l", "L"}:
        return None
    core = load()
    return Packed(view, core) if core is not None and core.accepts(view) else None
