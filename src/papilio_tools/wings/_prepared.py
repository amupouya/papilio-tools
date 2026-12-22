from __future__ import annotations

from array import array
from collections.abc import Callable, Iterable, Iterator, Sequence
from dataclasses import dataclass
from itertools import islice
from typing import TYPE_CHECKING, Generic, TypeVar, cast, overload

from ._columns import encode
from ._packed import ROW_FORMAT, Core, JoinOp, SetOp, load
from ._rel import Group, filter_keys

if TYPE_CHECKING:
    from _typeshed import SupportsRichComparison

T = TypeVar("T", covariant=True)
R = TypeVar("R")
K = TypeVar("K")
U = TypeVar("U")


@dataclass(frozen=True, slots=True)
class Entry(Generic[T]):
    selector: Callable[[T], object]
    values: tuple[object, ...]
    handle: object | None
    sortable: bool
    domains: tuple[tuple[int, bool], ...] = ()
    composite: bool = False


class Prepared(Sequence[T]):
    """Rows and precomputed selector results, kept in source encounter order."""

    __slots__ = ("_rows", "_entries", "core")

    def __init__(
        self, rows: tuple[T, ...], entries: dict[int, Entry[T]], core: Core | None, /
    ) -> None:
        self._rows = rows
        self._entries = entries
        self.core = core

    def __len__(self) -> int:
        return len(self._rows)

    def __iter__(self) -> Iterator[T]:
        return iter(self._rows)

    @overload
    def __getitem__(self, index: int, /) -> T: ...

    @overload
    def __getitem__(self, index: slice, /) -> tuple[T, ...]: ...

    def __getitem__(self, index: int | slice, /) -> T | tuple[T, ...]:
        return self._rows[index]

    def entry(self, selector: Callable[[T], object], /) -> Entry[T] | None:
        selector_id = id(selector)
        return self._entries.get(selector_id)


def prepare(
    source: Iterable[R],
    selector: Callable[[R], object],
    /,
    *others: Callable[[R], object],
) -> Prepared[R]:
    """Evaluate the supplied selectors once per row, retaining the original rows."""
    members = {id(fn): fn for fn in (selector, *others)}.values()
    unique = tuple(members)
    rows: list[R] = []
    values: list[list[object]] = [[] for _ in unique]
    pairs = zip(unique, values, strict=True)
    inputs = tuple(pairs)
    for row in source:
        rows.append(row)
        for pick, column in inputs:
            selected = pick(row)
            column.append(selected)

    core = load()
    entries: dict[int, Entry[R]] = {}
    for pick, column in inputs:
        cached = tuple(column)
        column.clear()
        packed = encode(cached) if core is not None else None
        handle = None
        if core and packed:
            size = len(cached)
            handle = core.prepare_keys(size, packed.columns)
        entries[id(pick)] = (
            Entry(
                pick, cached, handle, packed.sortable, packed.domains, packed.composite
            )
            if packed is not None
            else Entry(pick, cached, None, False)
        )
    rows_tuple = tuple(rows)
    return Prepared(rows_tuple, entries, core)


@dataclass(frozen=True, slots=True)
class Plan(Generic[T]):
    store: Prepared[T]
    start: Callable[[], Iterator[int]] | None = None
    buffer: Callable[[], memoryview] | None = None

    def indices(self) -> Iterator[int]:
        if self.buffer is not None:
            buffer = self.buffer()
            return iter(buffer)
        if self.start is not None:
            return self.start()
        size = len(self.store)
        positions = range(size)
        return iter(positions)

    def native_rows(self) -> memoryview | None:
        if self.buffer is not None:
            return self.buffer()
        if self.start is None:
            return None
        rows = self.start()
        data = array(ROW_FORMAT, rows)
        return memoryview(data)

    def __iter__(self) -> Iterator[T]:
        indices = self.indices()
        return map(self.store.__getitem__, indices)

    def cached(self, selector: Callable[[T], U], /) -> tuple[U, ...] | None:
        entry = self.store.entry(selector)
        # Exact callback identity makes the captured result type the same.
        return cast("tuple[U, ...]", entry.values) if entry is not None else None

    def keyed(self, selector: Callable[[T], K], /) -> Iterator[tuple[K, T]]:
        keys = self.cached(selector)
        for i in self.indices():
            row = self.store[i]
            yield (keys[i] if keys is not None else selector(row)), row

    def aggregate(
        self, key: Callable[[T], K], seed: Callable[[K], U], add: Callable[[U, T], U], /
    ) -> Iterator[tuple[K, U]]:
        states: dict[K, U] = {}
        for name, row in self.keyed(key):
            state = states[name] if name in states else seed(name)
            states[name] = add(state, row)
        yield from states.items()

    def filter(
        self,
        predicate: Callable[[T], object],
        choose: Callable[
            [Callable[[int], bool], Iterable[int]], Iterator[int]
        ] = filter,
        /,
    ) -> Plan[T]:
        found = self.cached(predicate)

        def keep(i: int) -> bool:
            value = found[i] if found is not None else predicate(self.store[i])
            return bool(value)

        def selected() -> Iterator[int]:
            indices = self.indices()
            return choose(keep, indices)

        return Plan(self.store, selected)

    def transform(
        self, transform: Callable[[Iterator[int]], Iterator[int]], /
    ) -> Plan[T]:
        def transformed() -> Iterator[int]:
            indices = self.indices()
            return transform(indices)

        return Plan(self.store, transformed)

    def entries(
        self, key: Callable[[T], K], value: Callable[[T], U], /
    ) -> Iterator[tuple[K, U]]:
        keys, values = self.cached(key), self.cached(value)
        for i in self.indices():
            row = self.store[i]
            name = keys[i] if keys is not None else key(row)
            result = values[i] if values is not None else value(row)
            yield name, result

    def slice(self, start: int, stop: int | None, /) -> Plan[T]:
        return self.transform(lambda rows: islice(rows, start, stop))

    def distinct(self, key: Callable[[T], object], /) -> Plan[T] | None:
        entry = self.store.entry(key)
        if entry is None:
            return None
        core, handle = self.store.core, entry.handle
        if core is not None and handle is not None:

            def native() -> memoryview:
                row_indices = self.native_rows()
                selected = core.prepared_distinct(handle, row_indices)
                return memoryview(selected).cast(ROW_FORMAT)

            return Plan(self.store, buffer=native)

        def unique() -> Iterator[int]:
            seen: set[object] = set()
            for row in self.indices():
                value = entry.values[row]
                if value not in seen:
                    seen.add(value)
                    yield row

        return Plan(self.store, unique)

    def group(self, key: Callable[[T], K], /) -> Iterator[Group[K, T]]:
        keys = self.cached(key)
        entry = self.store.entry(key)
        core = self.store.core
        if (
            keys is not None
            and core is not None
            and entry is not None
            and entry.handle is not None
        ):
            row_indices = self.native_rows()
            for members in core.prepared_group(entry.handle, row_indices):
                positions = memoryview(members).cast(ROW_FORMAT)
                selected_rows = map(self.store.__getitem__, positions)
                rows = tuple(selected_rows)
                yield Group(keys[positions[0]], rows)
            return
        groups: dict[K, list[T]] = {}
        for i in self.indices():
            row = self.store[i]
            name = keys[i] if keys is not None else key(row)
            groups.setdefault(name, []).append(row)
        for name, rows in groups.items():
            rows_tuple = tuple(rows)
            yield Group(name, rows_tuple)

    def count(self, key: Callable[[T], K], /) -> Iterator[tuple[K, int]]:
        keys = self.cached(key)
        entry = self.store.entry(key)
        core = self.store.core
        if (
            keys is not None
            and core is not None
            and entry is not None
            and entry.handle is not None
        ):
            row_indices = self.native_rows()
            for i, count in core.prepared_count(entry.handle, row_indices):
                yield keys[i], count
            return
        counts: dict[K, int] = {}
        for i in self.indices():
            name = keys[i] if keys is not None else key(self.store[i])
            counts[name] = counts.get(name, 0) + 1
        yield from counts.items()

    def _handles(
        self,
        other: Plan[U],
        left: Callable[[T], object],
        right: Callable[[U], object],
        /,
    ) -> tuple[Core, object, object, bool] | None:
        core = self.store.core
        lentry, rentry = self.store.entry(left), other.store.entry(right)
        if core is None or lentry is None or rentry is None:
            return None
        a, b = lentry.handle, rentry.handle
        if (
            a is None
            or b is None
            or lentry.domains != rentry.domains
            or lentry.composite != rentry.composite
        ):
            return None
        return core, a, b, lentry.composite

    def native_set(
        self,
        other: Plan[U],
        left: Callable[[T], object],
        right: Callable[[U], object],
        mode: SetOp,
        /,
    ) -> Callable[[], tuple[bytes, bytes]] | None:
        handles = self._handles(other, left, right)
        if handles is None:
            return None
        core, a, b, _ = handles

        def combine() -> tuple[bytes, bytes]:
            left_rows = self.native_rows()
            right_rows = other.native_rows()
            return core.set_prepared(a, left_rows, b, right_rows, mode)

        return combine

    def filter_keys(
        self,
        key: Callable[[T], object],
        keys: Callable[[], Iterable[object]],
        intersect: bool,
        /,
    ) -> Plan[T]:
        cached = self.cached(key)

        def start() -> Iterator[int]:
            source = (
                ((cached[i], i) for i in self.indices())
                if cached is not None
                else ((key(self.store[i]), i) for i in self.indices())
            )
            right_keys = keys()
            return filter_keys(source, right_keys, intersect)

        return Plan(self.store, start)

    def extreme(
        self, key: Callable[[T], SupportsRichComparison], maximum: bool, /
    ) -> T:
        core = self.store.core
        entry = self.store.entry(key)
        if (
            core is not None
            and entry is not None
            and entry.handle is not None
            and entry.sortable
        ):
            row_indices = self.native_rows()
            best = core.prepared_extreme(entry.handle, row_indices, maximum)
            if best is None:
                raise ValueError("Query is empty")
            return self.store[best]
        choose = max if maximum else min
        cached = self.cached(key)
        if cached is None:
            return choose(self, key=key)
        indices = self.indices()
        best = choose(indices, key=cached.__getitem__)
        return self.store[best]

    def native_join(
        self,
        other: Plan[U],
        left: Callable[[T], object],
        right: Callable[[U], object],
        mode: JoinOp,
        /,
    ) -> Callable[[], Iterator[tuple[T | None, U | None]]] | None:
        handles = self._handles(other, left, right)
        if handles is None:
            return None
        core, a, b, match_nulls = handles

        def joined() -> Iterator[tuple[T | None, U | None]]:
            row_indices = self.native_rows()
            other_indices = other.native_rows()
            cursor = core.join_prepared(
                a, row_indices, b, other_indices, mode, match_nulls
            )
            while (pair := core.join_next(cursor)) is not None:
                i, j = pair
                yield (
                    self.store[i] if i >= 0 else None,
                    other.store[j] if j >= 0 else None,
                )

        return joined

    def ordered(
        self,
        rules: tuple[tuple[Callable[[T], SupportsRichComparison] | None, bool], ...],
        /,
    ) -> Plan[T]:
        core = self.store.core
        packed: list[tuple[object, bool]] = []
        if core is not None:
            for selector, descending in rules:
                entry = self.store.entry(selector) if selector is not None else None
                if entry is None or entry.handle is None or not entry.sortable:
                    break
                packed.append((entry.handle, descending))
        if core is not None and len(packed) == len(rules):
            options = tuple(packed)

            def native() -> memoryview:
                row_indices = self.native_rows()
                selected = core.prepared_order(options, row_indices)
                return memoryview(selected).cast(ROW_FORMAT)

            return Plan(self.store, buffer=native)

        def ordered() -> Iterator[int]:
            indices = self.indices()
            ids = list(indices)
            for selector, descending in reversed(rules):
                if selector is None:
                    values = cast("Sequence[SupportsRichComparison]", self.store)
                    ids.sort(key=values.__getitem__, reverse=descending)
                    continue
                cached = self.cached(selector)
                if cached is not None:
                    ids.sort(key=cached.__getitem__, reverse=descending)
                else:
                    ids.sort(
                        key=lambda i, selector=selector: selector(self.store[i]),
                        reverse=descending,
                    )
            return iter(ids)

        return Plan(self.store, ordered)
