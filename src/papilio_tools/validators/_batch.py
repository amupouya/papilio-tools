from collections.abc import Callable, Hashable, Iterable
from dataclasses import dataclass
from typing import Generic, TypeVar, overload

_Key = TypeVar("_Key", bound=Hashable)
_Row = TypeVar("_Row", covariant=True)
_Issue = TypeVar("_Issue", covariant=True)


@dataclass(frozen=True, slots=True)
class BatchResult(Generic[_Row, _Issue]):
    """Accepted items and errors, each in input order."""

    items: tuple[_Row, ...]
    errors: tuple[_Issue, ...]


@overload
def validate_each(
    rows: Iterable[_Row],
    predicate: Callable[[_Row], bool],
    *,
    error: None = None,
) -> BatchResult[_Row, ValueError]: ...


@overload
def validate_each(
    rows: Iterable[_Row],
    predicate: Callable[[_Row], bool],
    *,
    error: Callable[[int, _Row], _Issue],
) -> BatchResult[_Row, _Issue]: ...


def validate_each(
    rows: Iterable[_Row],
    predicate: Callable[[_Row], bool],
    *,
    error: Callable[[int, _Row], _Issue] | None = None,
) -> BatchResult[_Row, _Issue | ValueError]:
    """Check every row once and collect an error for each rejected position.

    An error factory receives the zero-based index and rejected row. Both
    accepted items and errors retain input order. Callback exceptions
    propagate rather than being collected.
    """
    items: list[_Row] = []
    errors: list[_Issue | ValueError] = []
    for index, row in enumerate(rows):
        if predicate(row):
            items.append(row)
        elif error is not None:
            exception = error(index, row)
            errors.append(exception)
        else:
            message = f"Item at index {index} did not satisfy the predicate"
            failure = ValueError(message)
            errors.append(failure)
    items_tuple = tuple(items)
    errors_tuple = tuple(errors)
    return BatchResult(items_tuple, errors_tuple)


@overload
def match_batch(
    requested: Iterable[_Key],
    rows: Iterable[_Row],
    *,
    key: Callable[[_Row], _Key],
    error: None = None,
    deduplicate: bool = True,
) -> BatchResult[_Row, ValueError]: ...


@overload
def match_batch(
    requested: Iterable[_Key],
    rows: Iterable[_Row],
    *,
    key: Callable[[_Row], _Key],
    error: Callable[[int, _Key], _Issue],
    deduplicate: bool = True,
) -> BatchResult[_Row, _Issue]: ...


def match_batch(
    requested: Iterable[_Key],
    rows: Iterable[_Row],
    *,
    key: Callable[[_Row], _Key],
    error: Callable[[int, _Key], _Issue] | None = None,
    deduplicate: bool = True,
) -> BatchResult[_Row, _Issue | ValueError]:
    """Match requested keys against rows and collect a result for each miss.

    Use the last row for duplicate row keys. With deduplication enabled, only
    the first position of a requested key counts. Missing keys never raise by
    themselves, even when none match. Callback exceptions propagate.
    """
    by_key = {key(row): row for row in rows}
    seen: set[_Key] = set()
    items: list[_Row] = []
    errors: list[_Issue | ValueError] = []
    for index, value in enumerate(requested):
        if deduplicate:
            if value in seen:
                continue
            seen.add(value)
        if value in by_key:
            items.append(by_key[value])
        elif error is not None:
            exception = error(index, value)
            errors.append(exception)
        else:
            failure = ValueError(f"No match for requested key at index {index}")
            errors.append(failure)
    items_tuple = tuple(items)
    errors_tuple = tuple(errors)
    return BatchResult(items_tuple, errors_tuple)
