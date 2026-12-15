from collections.abc import Callable, Hashable, Iterable, Iterator
from dataclasses import dataclass
from typing import Generic, Literal, TypeVar

T = TypeVar("T")
U = TypeVar("U")
K = TypeVar("K")
JoinKind = Literal["inner", "left", "full"]


@dataclass(frozen=True, slots=True)
class Group(Generic[K, T]):
    key: K
    items: tuple[T, ...]

    def __iter__(self) -> Iterator[T]:
        return iter(self.items)

    def __len__(self) -> int:
        return len(self.items)


def identity(value: T, /) -> T:
    return value


def group(source: Iterable[T], key: Callable[[T], K], /) -> Iterator[Group[K, T]]:
    groups: dict[K, list[T]] = {}
    for item in source:
        group_key = key(item)
        groups.setdefault(group_key, []).append(item)

    def grouped() -> Iterator[Group[K, T]]:
        for name, items in groups.items():
            members = tuple(items)
            yield Group(name, members)

    return grouped()


def counts(source: Iterable[T], key: Callable[[T], K], /) -> Iterator[tuple[K, int]]:
    result: dict[K, int] = {}
    for item in source:
        name = key(item)
        result[name] = result.get(name, 0) + 1
    entries = result.items()
    return iter(entries)


def aggregates(
    source: Iterable[T],
    key: Callable[[T], K],
    seed: Callable[[K], U],
    add: Callable[[U, T], U],
    /,
) -> Iterator[tuple[K, U]]:
    result: dict[K, U] = {}
    for item in source:
        name = key(item)
        state = result[name] if name in result else seed(name)
        result[name] = add(state, item)
    entries = result.items()
    return iter(entries)


def lookup(source: Iterable[T], key: Callable[[T], object], /) -> dict[object, list[T]]:
    groups: dict[object, list[T]] = {}
    for item in source:
        value = key(item)
        if value is not None:
            groups.setdefault(value, []).append(item)
    return groups


def groups_joined(
    left: Iterable[T],
    right: Iterable[U],
    left_key: Callable[[T], Hashable],
    right_key: Callable[[U], Hashable],
    /,
) -> Iterator[tuple[T, tuple[U, ...]]]:
    index = {name: tuple(members) for name, members in lookup(right, right_key).items()}
    for item in left:
        key = left_key(item)
        yield (item, index.get(key, ()))


def pairs(
    left: Iterable[T],
    right: Iterable[U],
    left_key: Callable[[T], object],
    right_key: Callable[[U], object],
    how: JoinKind,
    /,
) -> Iterator[tuple[T | None, U | None]]:
    if how != "full":
        index = lookup(right, right_key)
        for item in left:
            key_value = left_key(item)
            matches = index.get(key_value)
            if matches is not None:
                for match in matches:
                    yield item, match
            elif how == "left":
                yield item, None
        return

    # Store right keys once so unmatched items can be emitted in encounter order.
    entries: list[tuple[object, U]] = []
    right_index: dict[object, list[U]] = {}
    for item in right:
        value = right_key(item)
        entries.append((value, item))
        if value is not None:
            right_index.setdefault(value, []).append(item)
    matched: set[object] = set()
    for item in left:
        value = left_key(item)
        matches = right_index.get(value)
        if matches is None:
            yield item, None
        else:
            matched.add(value)
            for match in matches:
                yield item, match
    for value, item in entries:
        if value not in matched:
            yield None, item


def distinct_keys(source: Iterable[tuple[object, T]], /) -> Iterator[T]:
    seen: set[object] = set()
    for key, row in source:
        if key not in seen:
            seen.add(key)
            yield row


def filter_keys(
    left: Iterable[tuple[object, T]], keys: Iterable[object], intersect: bool, /
) -> Iterator[T]:
    members = set(keys)
    if intersect:
        for key, row in left:
            if key in members:
                members.remove(key)
                yield row
    else:
        for key, row in left:
            if key not in members:
                members.add(key)
                yield row


def set_filter(
    left: Iterable[T],
    right: Iterable[T],
    key: Callable[[T], object],
    intersect: bool,
    /,
) -> Iterator[T]:
    mapped = map(key, right)
    return filter_keys(((key(item), item) for item in left), mapped, intersect)
