from __future__ import annotations

from collections.abc import Callable, Iterable, Iterator
from itertools import chain
from typing import Literal, TypeVar

from papilio_tools.seq import Seq

from ._packed import ROW_FORMAT, JoinOp, SetOp
from ._prepared import Plan
from ._rel import distinct_keys, filter_keys, groups_joined, pairs

T = TypeVar("T")
U = TypeVar("U")
K = TypeVar("K")


def _keyed(
    source: Iterable[T], plan: Plan[T] | None, key: Callable[[T], K], /
) -> Iterator[tuple[K, T]]:
    if plan is not None:
        return plan.keyed(key)
    return ((key(row), row) for row in source)


def _key(pair: tuple[K, object], /) -> K:
    return pair[0]


def _row(pair: tuple[object, T] | None, /) -> T | None:
    return pair[1] if pair is not None else None


def join_prepared(
    left: Iterable[T],
    right: Iterable[U],
    lhs: Plan[T] | None,
    rhs: Plan[U] | None,
    left_key: Callable[[T], object],
    right_key: Callable[[U], object],
    mode: Literal["inner", "left", "right", "full"],
    /,
) -> Callable[[], Iterator[tuple[T | None, U | None]]]:
    if lhs is not None and rhs is not None:
        if mode == "right":
            swap = rhs.native_join(lhs, right_key, left_key, JoinOp.LEFT)
            if swap is not None:
                return lambda: ((b, a) for a, b in swap())
        else:
            code = {"inner": JoinOp.INNER, "left": JoinOp.LEFT, "full": JoinOp.FULL}[
                mode
            ]
            native = lhs.native_join(rhs, left_key, right_key, code)
            if native is not None:
                return native

    def start() -> Iterator[tuple[T | None, U | None]]:
        a = _keyed(left, lhs, left_key)
        b = _keyed(right, rhs, right_key)
        if mode == "right":
            for y, x in pairs(b, a, _key, _key, "left"):
                yield _row(x), _row(y)
        else:
            for x, y in pairs(a, b, _key, _key, mode):
                yield _row(x), _row(y)

    return start


def group_join_prepared(
    left: Iterable[T],
    right: Iterable[U],
    lhs: Plan[T] | None,
    rhs: Plan[U] | None,
    left_key: Callable[[T], object],
    right_key: Callable[[U], object],
    /,
) -> Iterator[tuple[T, tuple[U, ...]]]:
    a = _keyed(left, lhs, left_key)
    b = _keyed(right, rhs, right_key)
    for (_, item), members in groups_joined(a, b, _key, _key):
        yield item, tuple(value for _, value in members)


def set_prepared(
    left: Iterable[T],
    right: Iterable[T],
    lhs: Plan[T] | None,
    rhs: Plan[T] | None,
    key: Callable[[T], object],
    mode: SetOp,
    /,
) -> Plan[T] | Seq[T]:
    if lhs is not None and rhs is not None:
        native = lhs.native_set(rhs, key, key, mode)
        if native is not None:
            if mode != SetOp.UNION:

                def buffer() -> memoryview:
                    data, _ = native()
                    return memoryview(data).cast(ROW_FORMAT)

                return Plan(lhs.store, buffer=buffer)

            def combine() -> Iterator[T]:
                data, side = native()
                indices = memoryview(data).cast(ROW_FORMAT)
                for i, is_right in zip(indices, side, strict=True):
                    yield rhs.store[i] if is_right else lhs.store[i]

            return Seq(combine)
    if mode == SetOp.UNION:

        def union() -> Iterator[T]:
            left_items = _keyed(left, lhs, key)
            right_items = _keyed(right, rhs, key)
            combined = chain(left_items, right_items)
            return distinct_keys(combined)

        return Seq(union)

    def right_keys() -> Iterator[object]:
        return (name for name, _ in _keyed(right, rhs, key))

    intersect = mode == SetOp.INTERSECT
    if lhs is not None:
        return lhs.filter_keys(key, right_keys, intersect)

    def select() -> Iterator[T]:
        items = _keyed(left, lhs, key)
        keys = right_keys()
        return filter_keys(items, keys, intersect)

    return Seq(select)
