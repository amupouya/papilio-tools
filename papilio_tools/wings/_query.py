from __future__ import annotations

from collections import deque
from collections.abc import Callable, Hashable, Iterable, Iterator, Sized
from decimal import Decimal
from fractions import Fraction
from functools import reduce as fold
from itertools import chain, dropwhile, islice, takewhile, zip_longest
from random import Random
from random import shuffle as shuffle_items
from statistics import mean
from typing import TYPE_CHECKING, Generic, Literal, TypeGuard, TypeVar, cast, overload

from papilio_tools import seq

from ._iterops import skip_tail, take_tail
from ._packed import JoinOp, Packed, SetOp
from ._packed import prepare as pack_view
from ._prepared import Plan, Prepared
from ._prepared_rel import group_join_prepared, join_prepared, set_prepared
from ._rel import (
    Group,
    aggregates,
    counts,
    filter_keys,
    group,
    groups_joined,
    identity,
    pairs,
    set_filter,
)

if TYPE_CHECKING:
    from _typeshed import SupportsRichComparison

T = TypeVar("T", covariant=True)
U = TypeVar("U")
V = TypeVar("V")
K = TypeVar("K", bound=Hashable)
C = TypeVar("C", bound="SupportsRichComparison")
N = TypeVar("N", int, float, Decimal, Fraction)


class Query(Generic[T]):
    """Composable, lazy in-memory operations over ordinary Python values."""

    __slots__ = ("_source", "_packed", "_prepared", "_measure")

    def __init__(
        self,
        source: Iterable[T],
        /,
        *,
        packed: Packed[T] | None = None,
        prepared: Plan[T] | None = None,
        measure: Callable[[], int | None] | None = None,
    ) -> None:
        self._source = source
        self._packed = packed
        self._prepared = prepared
        self._measure = measure

    def __iter__(self) -> Iterator[T]:
        return iter(self._source)

    @overload
    def where(self, predicate: Callable[[T], TypeGuard[U]], /) -> Query[U]: ...

    @overload
    def where(self, predicate: Callable[[T], object], /) -> Query[T]: ...

    def where(self, predicate: Callable[[T], object], /) -> Query[object]:
        if self._prepared is not None:
            plan = self._prepared.filter(predicate)
            return Query(plan, prepared=plan)
        return _lazy(lambda: filter(predicate, self))

    def select(self, selector: Callable[[T], U], /) -> Query[U]:
        plan = self._prepared
        if plan is not None:
            cached = plan.cached(selector)
            if cached is not None:

                def selected() -> Iterator[U]:
                    indices = plan.indices()
                    return map(cached.__getitem__, indices)

                source = seq.Seq(selected)
                return Query(source, measure=self.try_count)
        source = seq.Seq(lambda: map(selector, self))
        return Query(source, measure=self.try_count)

    def select_many(self, selector: Callable[[T], Iterable[U]], /) -> Query[U]:
        flattened = seq.iter(self).flat_map(selector)
        return Query(flattened)

    def of_type(self, kind: type[U], /) -> Query[U]:
        def check(value: T) -> TypeGuard[U]:
            return isinstance(value, kind)

        return self.where(check)

    def cast(self, kind: type[U], /) -> Query[U]:
        """Check each element's type as it is read; do not convert it."""

        def checked() -> Iterator[U]:
            for value in self:
                if not isinstance(value, kind):
                    raise TypeError(
                        f"Expected {kind.__name__}, got {type(value).__name__}"
                    )
                yield value

        return _lazy(checked)

    def index(self, start: int = 0, /) -> Query[tuple[int, T]]:
        source = seq.Seq(lambda: enumerate(self, start))
        return Query(source, measure=self.try_count)

    def take(self, count: int, /) -> Query[T]:
        if count < 0:
            raise ValueError("take count must be nonnegative")

        def measure() -> int | None:
            total = self.try_count()
            return _take_count(total, count)

        if self._prepared is not None:
            plan = self._prepared.slice(0, count)
            return Query(plan, prepared=plan, measure=measure)
        taken = seq.iter(self).take(count)
        return Query(taken, measure=measure)

    def skip(self, count: int, /) -> Query[T]:
        if count < 0:
            raise ValueError("skip count must be nonnegative")

        def measure() -> int | None:
            total = self.try_count()
            return _skip_count(total, count)

        if self._prepared is not None:
            plan = self._prepared.slice(count, None)
            return Query(plan, prepared=plan, measure=measure)
        skipped = seq.iter(self).skip(count)
        return Query(skipped, measure=measure)

    def take_last(self, count: int, /) -> Query[T]:
        if count < 0:
            raise ValueError("take_last count must be nonnegative")

        def measure() -> int | None:
            total = self.try_count()
            return _take_count(total, count)

        if self._prepared is not None:
            plan = self._prepared.transform(lambda rows: take_tail(rows, count))
            return Query(plan, prepared=plan, measure=measure)
        sequence = seq.Seq(lambda: take_tail(self, count))
        return Query(sequence, measure=measure)

    def skip_last(self, count: int, /) -> Query[T]:
        if count < 0:
            raise ValueError("skip_last count must be nonnegative")

        def measure() -> int | None:
            total = self.try_count()
            return _skip_count(total, count)

        if self._prepared is not None:
            plan = self._prepared.transform(lambda rows: skip_tail(rows, count))
            return Query(plan, prepared=plan, measure=measure)
        sequence = seq.Seq(lambda: skip_tail(self, count))
        return Query(sequence, measure=measure)

    def take_while(self, predicate: Callable[[T], object], /) -> Query[T]:
        if self._prepared is not None:
            plan = self._prepared.filter(predicate, takewhile)
            return Query(plan, prepared=plan)
        taken = seq.iter(self).take_while(predicate)
        return Query(taken)

    def skip_while(self, predicate: Callable[[T], object], /) -> Query[T]:
        if self._prepared is not None:
            plan = self._prepared.filter(predicate, dropwhile)
            return Query(plan, prepared=plan)
        skipped = seq.iter(self).skip_while(predicate)
        return Query(skipped)

    def chunk(self, size: int, /) -> Query[tuple[T, ...]]:
        chunks = seq.iter(self).chunk(size)
        return Query(chunks)

    def reverse(self) -> Query[T]:
        if self._prepared is not None:
            plan = self._prepared.transform(_reversed)
            return Query(plan, prepared=plan, measure=self.try_count)

        def reverse_items() -> Iterator[T]:
            rows = iter(self)
            return _reversed(rows)

        sequence = seq.Seq(reverse_items)
        return Query(sequence, measure=self.try_count)

    def shuffle(self, rng: Random | None = None, /) -> Query[T]:
        pick = rng.shuffle if rng is not None else shuffle_items
        if self._prepared is not None:
            plan = self._prepared.transform(lambda rows: _shuffled(rows, pick))
            return Query(plan, prepared=plan, measure=self.try_count)

        def shuffled() -> Iterator[T]:
            rows = iter(self)
            return _shuffled(rows, pick)

        source = seq.Seq(shuffled)
        return Query(source, measure=self.try_count)

    def concat(self, other: Iterable[U], /) -> Query[T | U]:
        return _lazy(lambda: chain(self, other))

    @overload
    def zip(
        self, other: Iterable[U], /, *, strict: bool = False
    ) -> Query[tuple[T, U]]: ...

    @overload
    def zip(
        self, other: Iterable[U], third: Iterable[V], /, *, strict: bool = False
    ) -> Query[tuple[T, U, V]]: ...

    def zip(
        self,
        other: Iterable[U],
        third: Iterable[V] | None = None,
        /,
        *,
        strict: bool = False,
    ) -> Query[tuple[T, U] | tuple[T, U, V]]:
        if third is None:
            return _lazy(lambda: zip(self, other, strict=strict))
        return _lazy(lambda: zip(self, other, third, strict=strict))

    def append(self, item: U, /) -> Query[T | U]:
        return self.concat((item,))

    def prepend(self, item: U, /) -> Query[T | U]:
        return _lazy(lambda: chain((item,), self))

    def distinct(self, *, key: Callable[[T], Hashable] | None = None) -> Query[T]:
        if key is not None and self._prepared is not None:
            plan = self._prepared.distinct(key)
            if plan is not None:
                return Query(plan, prepared=plan)
        if key is None and self._packed is not None:
            packed = self._packed.add(("distinct", False))
            return Query(packed, packed=packed)
        return _lazy(lambda: seq.unique(self, key=key))

    def _native_other(self, other: Iterable[U], /) -> Packed[U] | None:
        if self._packed is not None and isinstance(other, Query):
            packed = other._packed
            if packed is not None and self._packed.compatible(packed):
                return packed
        return None

    def _set(
        self, other: Iterable[T], key: Callable[[T], Hashable] | None, mode: SetOp, /
    ) -> Query[T]:
        packed = self._packed
        partner = (
            self._native_other(other) if packed is not None and key is None else None
        )
        if packed is not None and partner is not None:
            return _lazy(lambda: packed.combine(partner, mode))
        lhs, rhs = self._prepared, _prepared_source(other)
        pick = key if key is not None else identity
        if lhs is not None or rhs is not None:
            source = set_prepared(self, other, lhs, rhs, pick, mode)
            return Query(source, prepared=source if isinstance(source, Plan) else None)
        if mode == SetOp.UNION:

            def union_items() -> Iterator[T]:
                combined = chain(self, other)
                return seq.unique(combined, key=key)

            return _lazy(union_items)
        return _lazy(lambda: set_filter(self, other, pick, mode == SetOp.INTERSECT))

    def union(
        self, other: Iterable[T], /, *, key: Callable[[T], Hashable] | None = None
    ) -> Query[T]:
        return self._set(other, key, SetOp.UNION)

    def intersect(
        self, other: Iterable[T], /, *, key: Callable[[T], Hashable] | None = None
    ) -> Query[T]:
        return self._set(other, key, SetOp.INTERSECT)

    def except_(
        self, other: Iterable[T], /, *, key: Callable[[T], Hashable] | None = None
    ) -> Query[T]:
        return self._set(other, key, SetOp.EXCEPT)

    def _by_keys(
        self, keys: Iterable[K], key: Callable[[T], K], intersect: bool, /
    ) -> Query[T]:
        lhs = self._prepared
        if lhs is not None:
            plan = lhs.filter_keys(key, lambda: keys, intersect)
            return Query(plan, prepared=plan)
        return _lazy(
            lambda: filter_keys(((key(row), row) for row in self), keys, intersect)
        )

    def intersect_by(self, keys: Iterable[K], /, *, key: Callable[[T], K]) -> Query[T]:
        """Keep the first row for each key present on the right."""
        return self._by_keys(keys, key, True)

    def except_by(self, keys: Iterable[K], /, *, key: Callable[[T], K]) -> Query[T]:
        """Keep the first row for each key absent from the right."""
        return self._by_keys(keys, key, False)

    def order_by(
        self,
        key: Callable[[T], SupportsRichComparison] | None = None,
        /,
        *,
        descending: bool = False,
    ) -> Ordered[T]:
        packed = (
            self._packed.add(("order", descending))
            if self._packed and key is None
            else None
        )
        return Ordered(self, ((key, descending),), packed=packed)

    @overload
    def group_by(self, key: None = None, /) -> Query[Group[T, T]]: ...

    @overload
    def group_by(self, key: Callable[[T], K], /) -> Query[Group[K, T]]: ...

    def group_by(
        self, key: Callable[[T], K] | None = None, /
    ) -> Query[Group[T, T] | Group[K, T]]:
        packed = self._packed
        if key is None and packed is not None:
            return _lazy(
                lambda: (Group(name, items) for name, items in packed.groups())
            )
        if key is None:
            return _lazy(lambda: group(self, identity))
        plan = self._prepared
        if plan is not None:
            return _lazy(lambda: plan.group(key))
        return _lazy(lambda: group(self, key))

    def count_by(self, key: Callable[[T], K], /) -> Query[tuple[K, int]]:
        plan = self._prepared
        if plan is not None:
            return _lazy(lambda: plan.count(key))
        return _lazy(lambda: counts(self, key))

    def aggregate_by(
        self, key: Callable[[T], K], seed: Callable[[K], U], add: Callable[[U, T], U], /
    ) -> Query[tuple[K, U]]:
        plan = self._prepared
        if plan is not None:
            return _lazy(lambda: plan.aggregate(key, seed, add))
        return _lazy(lambda: aggregates(self, key, seed, add))

    @overload
    def join(
        self,
        other: Iterable[U],
        /,
        *,
        left_key: Callable[[T], Hashable] | None = None,
        right_key: Callable[[U], Hashable] | None = None,
        how: Literal["inner"] = "inner",
    ) -> Query[tuple[T, U]]: ...

    @overload
    def join(
        self,
        other: Iterable[U],
        /,
        *,
        left_key: Callable[[T], Hashable] | None = None,
        right_key: Callable[[U], Hashable] | None = None,
        how: Literal["left"],
    ) -> Query[tuple[T, U | None]]: ...

    @overload
    def join(
        self,
        other: Iterable[U],
        /,
        *,
        left_key: Callable[[T], Hashable] | None = None,
        right_key: Callable[[U], Hashable] | None = None,
        how: Literal["right"],
    ) -> Query[tuple[T | None, U]]: ...

    @overload
    def join(
        self,
        other: Iterable[U],
        /,
        *,
        left_key: Callable[[T], Hashable] | None = None,
        right_key: Callable[[U], Hashable] | None = None,
        how: Literal["full"],
    ) -> Query[tuple[T | None, U | None]]: ...

    def join(
        self,
        other: Iterable[U],
        /,
        *,
        left_key: Callable[[T], Hashable] | None = None,
        right_key: Callable[[U], Hashable] | None = None,
        how: Literal["inner", "left", "right", "full"] = "inner",
    ) -> Query[tuple[T | None, U | None]]:
        packed = self._packed
        by_identity = left_key is None and right_key is None
        partner = (
            self._native_other(other) if packed is not None and by_identity else None
        )
        if how not in ("inner", "left", "right", "full"):
            raise ValueError(f"Unknown join kind: {how!r}")
        left_pick = left_key if left_key is not None else identity
        right_pick = right_key if right_key is not None else identity
        lhs = self._prepared
        rhs = _prepared_source(other)
        if lhs is not None or rhs is not None:
            start = join_prepared(self, other, lhs, rhs, left_pick, right_pick, how)
            return _lazy(start)
        if how == "right":
            if packed is not None and partner is not None:
                return _lazy(
                    lambda: ((b, a) for a, b in partner.join(packed, JoinOp.LEFT))
                )
            return _lazy(
                lambda: (
                    (b, a) for a, b in pairs(other, self, right_pick, left_pick, "left")
                )
            )
        if packed is not None and partner is not None:
            code = {"inner": JoinOp.INNER, "left": JoinOp.LEFT, "full": JoinOp.FULL}[
                how
            ]
            return _lazy(lambda: packed.join(partner, code))
        return _lazy(lambda: pairs(self, other, left_pick, right_pick, how))

    def group_join(
        self,
        other: Iterable[U],
        /,
        *,
        left_key: Callable[[T], Hashable],
        right_key: Callable[[U], Hashable],
    ) -> Query[tuple[T, tuple[U, ...]]]:
        lhs, rhs = self._prepared, _prepared_source(other)
        if lhs is not None or rhs is not None:
            return _lazy(
                lambda: group_join_prepared(self, other, lhs, rhs, left_key, right_key)
            )
        return _lazy(lambda: groups_joined(self, other, left_key, right_key))

    def any(self, predicate: Callable[[T], object] | None = None, /) -> bool:
        if predicate is not None:
            mapped = map(predicate, self)
            return any(mapped)
        marker = object()
        self_iter = iter(self)
        return next(self_iter, marker) is not marker

    def all(self, predicate: Callable[[T], object], /) -> bool:
        mapped = map(predicate, self)
        return all(mapped)

    def contains(self, value: object, /) -> bool:
        return any(item is value or item == value for item in self)

    def try_count(self) -> int | None:
        """Return a known exact count without iterating or running selectors."""
        if self._measure is not None:
            return self._measure()
        prepared, packed = self._prepared, self._packed
        if prepared is not None and prepared.start is None and prepared.buffer is None:
            return len(prepared.store)
        if packed is not None and not packed.ops:
            return len(packed.view)
        if isinstance(self._source, Sized):
            try:
                return len(self._source)
            except OverflowError:
                return None
        return None

    def count(self, predicate: Callable[[T], object] | None = None, /) -> int:
        items = seq.iter(self)
        if predicate is not None:
            return items.filter(predicate).count()
        size = self.try_count()
        return size if size is not None else items.count()

    def sequence_equal(self, other: Iterable[object], /) -> bool:
        marker = object()
        return all(
            a is not marker and b is not marker and a == b
            for a, b in zip_longest(self, other, fillvalue=marker)
        )

    def first(self) -> T:
        try:
            self_iter = iter(self)
            return next(self_iter)
        except StopIteration:
            raise ValueError("Query is empty") from None

    @overload
    def first_or_default(self, /) -> T | None: ...

    @overload
    def first_or_default(self, default: U, /) -> T | U: ...

    def first_or_default(self, default: U | None = None, /) -> T | U | None:
        self_iter = iter(self)
        return next(self_iter, default)

    def last(self) -> T:
        tail = deque(self, maxlen=1)
        if not tail:
            raise ValueError("Query is empty")
        return tail[0]

    @overload
    def last_or_default(self, /) -> T | None: ...

    @overload
    def last_or_default(self, default: U, /) -> T | U: ...

    def last_or_default(self, default: U | None = None, /) -> T | U | None:
        tail = deque(self, maxlen=1)
        return tail[0] if tail else default

    def _single_iter(self) -> Iterator[T]:
        items = iter(self)
        marker = object()
        try:
            item = next(items)
        except StopIteration:
            return
        if next(items, marker) is not marker:
            raise ValueError("Query contains more than one element")
        yield item

    def single(self) -> T:
        try:
            items = self._single_iter()
            return next(items)
        except StopIteration:
            raise ValueError("Query is empty") from None

    @overload
    def single_or_default(self, /) -> T | None: ...

    @overload
    def single_or_default(self, default: U, /) -> T | U: ...

    def single_or_default(self, default: U | None = None, /) -> T | U | None:
        items = self._single_iter()
        return next(items, default)

    def element_at(self, index: int, /) -> T:
        if index < 0:
            raise IndexError(index)
        try:
            chunk = islice(self, index, None)
            return next(chunk)
        except StopIteration:
            raise IndexError(index) from None

    @overload
    def element_at_or_default(self, index: int, /) -> T | None: ...

    @overload
    def element_at_or_default(self, index: int, default: U, /) -> T | U: ...

    def element_at_or_default(
        self, index: int, default: U | None = None, /
    ) -> T | U | None:
        if index < 0:
            return default
        items = islice(self, index, None)
        return next(items, default)

    @overload
    def default_if_empty(self, /) -> Query[T | None]: ...

    @overload
    def default_if_empty(self, default: U, /) -> Query[T | U]: ...

    def default_if_empty(self, default: U | None = None, /) -> Query[T | U | None]:
        def start() -> Iterator[T | U | None]:
            items = iter(self)
            try:
                first = next(items)
            except StopIteration:
                yield default
            else:
                yield first
                yield from items

        return _lazy(start)

    def aggregate(self, initial: U, add: Callable[[U, T], U], /) -> U:
        return seq.iter(self).reduce(add, initial)

    def reduce(self: Query[U], add: Callable[[U, U], U], /) -> U:
        """Fold using the first element as the seed."""
        items = iter(self)
        try:
            start = next(items)
        except StopIteration:
            raise ValueError("Query is empty") from None
        return fold(add, items, start)

    def sum(self: Query[N]) -> N | int:
        if self._packed is not None:
            try:
                return self._packed.sum()
            except OverflowError:
                # The public Python result can exceed the native accumulator.
                pass
        return sum(self)

    def average(self: Query[N], /) -> N | float:
        return mean(self)

    def min(self: Query[C]) -> C:
        return min(self)

    def max(self: Query[C]) -> C:
        return max(self)

    def min_by(self, key: Callable[[T], SupportsRichComparison], /) -> T:
        """Return the first row with the smallest key."""
        plan = self._prepared
        return min(self, key=key) if plan is None else plan.extreme(key, False)

    def max_by(self, key: Callable[[T], SupportsRichComparison], /) -> T:
        """Return the first row with the greatest key."""
        plan = self._prepared
        return max(self, key=key) if plan is None else plan.extreme(key, True)

    def to_list(self) -> list[T]:
        return list(self)

    def to_tuple(self) -> tuple[T, ...]:
        return tuple(self)

    def to_set(self) -> set[T]:
        return set(self)

    def _entries(
        self, key: Callable[[T], K], value: Callable[[T], U], /
    ) -> Iterator[tuple[K, U]]:
        if self._prepared is not None:
            return self._prepared.entries(key, value)
        return ((key(row), value(row)) for row in self)

    @overload
    def to_dict(self, key: Callable[[T], K], /) -> dict[K, T]: ...

    @overload
    def to_dict(
        self, key: Callable[[T], K], value: Callable[[T], U], /
    ) -> dict[K, U]: ...

    def to_dict(
        self, key: Callable[[T], K], value: Callable[[T], U] | None = None, /
    ) -> dict[K, T] | dict[K, U]:
        if value is None:
            pairs = self._entries(key, identity)
            return _unique_dict(pairs)
        entries = self._entries(key, value)
        return _unique_dict(entries)

    @overload
    def to_lookup(self, key: Callable[[T], K], /) -> dict[K, tuple[T, ...]]: ...

    @overload
    def to_lookup(
        self, key: Callable[[T], K], value: Callable[[T], U], /
    ) -> dict[K, tuple[U, ...]]: ...

    def to_lookup(
        self, key: Callable[[T], K], value: Callable[[T], U] | None = None, /
    ) -> dict[K, tuple[T, ...]] | dict[K, tuple[U, ...]]:
        if value is None:
            pairs = self._entries(key, identity)
            return _multimap(pairs)
        entries = self._entries(key, value)
        return _multimap(entries)


class Ordered(Query[T]):
    __slots__ = ("_root", "_rules")

    def __init__(
        self,
        root: Query[T],
        rules: tuple[tuple[Callable[[T], SupportsRichComparison] | None, bool], ...],
        /,
        *,
        packed: Packed[T] | None = None,
    ) -> None:
        self._root = root
        self._rules = rules
        plan = root._prepared.ordered(rules) if root._prepared is not None else None
        if plan is not None:
            super().__init__(plan, prepared=plan, measure=root.try_count)
        else:
            source = packed if packed is not None else seq.Seq(self._sorted)
            super().__init__(source, packed=packed, measure=root.try_count)

    def _sorted(self) -> Iterator[T]:
        values = list(self._root)
        for key, descending in reversed(self._rules):
            # The no-selector overload accepts ordered elements.
            selector = (
                key
                if key is not None
                else cast("Callable[[T], SupportsRichComparison]", identity)
            )
            values.sort(key=selector, reverse=descending)
        return iter(values)

    def then_by(
        self, key: Callable[[T], SupportsRichComparison], /, *, descending: bool = False
    ) -> Ordered[T]:
        return Ordered(self._root, (*self._rules, (key, descending)))


def _take_count(size: int | None, count: int, /) -> int | None:
    if not count:
        return 0
    return min(size, count) if size is not None else None


def _skip_count(size: int | None, count: int, /) -> int | None:
    return max(0, size - count) if size is not None else None


def _reversed(rows: Iterator[U], /) -> Iterator[U]:
    values = list(rows)
    return reversed(values)


def _shuffled(rows: Iterator[U], pick: Callable[[list[U]], None], /) -> Iterator[U]:
    values = list(rows)
    pick(values)
    return iter(values)


def _unique_dict(entries: Iterable[tuple[K, U]], /) -> dict[K, U]:
    result: dict[K, U] = {}
    for key, value in entries:
        if key in result:
            raise ValueError(f"Duplicate key: {key!r}")
        result[key] = value
    return result


def _multimap(entries: Iterable[tuple[K, U]], /) -> dict[K, tuple[U, ...]]:
    result: dict[K, list[U]] = {}
    for key, value in entries:
        result.setdefault(key, []).append(value)
    return {key: tuple(values) for key, values in result.items()}


def _prepared_source(source: Iterable[U], /) -> Plan[U] | None:
    if isinstance(source, Query):
        return source._prepared  # pyright: ignore[reportPrivateUsage]
    if isinstance(source, Prepared):
        return Plan(source)
    return None


def _lazy(start: Callable[[], Iterator[U]], /) -> Query[U]:
    source = seq.Seq(start)
    return Query(source)


def query(source: Iterable[U], /) -> Query[U]:
    """Start a query without consuming its source."""
    if isinstance(source, Prepared):
        plan = Plan(source)
        return Query(plan, prepared=plan)
    if isinstance(source, memoryview):
        packed = pack_view(source)
        if packed is not None:
            return Query(packed, packed=packed)
    return Query(source)
