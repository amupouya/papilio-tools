from collections.abc import Iterator
from dataclasses import dataclass
from typing import assert_type

import pytest

from papilio_tools.validators import BatchResult, validate_each


@dataclass(frozen=True)
class InvalidQuantity:
    line: int
    quantity: int


def test_validate_each_collects_typed_issues_and_keeps_repeated_rows() -> None:
    accepted = ["editor", 10]
    rejected = ["viewer", -1]
    rows = iter((accepted, rejected, accepted, rejected, ["admin", 3]))

    def valid(row: list[str | int]) -> bool:
        quantity = row[1]
        return isinstance(quantity, int) and quantity > 0

    result = validate_each(
        rows,
        valid,
        error=lambda index, row: InvalidQuantity(index + 2, int(row[1])),
    )
    assert_type(result, BatchResult[list[str | int], InvalidQuantity])
    assert result.items == (accepted, accepted, ["admin", 3])
    assert result.items[0] is accepted
    assert result.errors == (InvalidQuantity(3, -1), InvalidQuantity(5, -1))
    assert not list(rows)


def test_validate_each_collects_default_errors_even_if_all_items_fail() -> None:
    rows = ["secret", ""]
    result = validate_each(rows, str.isdecimal)
    assert_type(result, BatchResult[str, ValueError])
    assert result.items == ()
    assert [str(error) for error in result.errors] == [
        "Item at index 0 did not satisfy the predicate",
        "Item at index 1 did not satisfy the predicate",
    ]


def test_validate_each_evaluates_items_once_and_skips_success_error_factories() -> None:
    evaluated: list[int] = []
    rejected: list[int] = []

    def predicate(item: int) -> bool:
        evaluated.append(item)
        return item % 2 == 0

    def error(index: int, item: int) -> tuple[int, int]:
        rejected.append(item)
        return index, item

    empty = validate_each((), predicate, error=error)
    assert empty.items == empty.errors == ()
    assert evaluated == rejected == []
    result = validate_each((0, 1, 0, 3), predicate, error=error)
    assert result.items == (0, 0)
    assert result.errors == ((1, 1), (3, 3))
    assert evaluated == [0, 1, 0, 3]
    assert rejected == [1, 3]


def test_validate_each_does_not_read_past_a_predicate_exception() -> None:
    def rows() -> Iterator[int]:
        yield 1
        yield 2
        yield 3

    def predicate(item: int) -> bool:
        if item == 2:
            raise RuntimeError("Predicate failed")
        return True

    def error(index: int, item: int) -> ValueError:
        pytest.fail(f"Unexpected rejection of {item} at index {index}")

    source = rows()
    with pytest.raises(RuntimeError, match="Predicate failed"):
        validate_each(source, predicate, error=error)
    assert next(source) == 3


def test_validate_each_propagates_error_factory_exceptions() -> None:
    def error(index: int, item: int) -> ValueError:
        raise RuntimeError(f"Factory failed for {item} at index {index}")

    with pytest.raises(RuntimeError, match="Factory failed for -1 at index 0"):
        validate_each((-1,), lambda item: item > 0, error=error)
