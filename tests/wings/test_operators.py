from collections.abc import Iterator
from dataclasses import dataclass
from decimal import Decimal
from fractions import Fraction
from importlib import import_module
from importlib.util import find_spec
from operator import add
from random import Random
from typing import Callable, assert_type, cast

import pytest

from papilio_tools import wings


@dataclass(frozen=True)
class Order:
    id: int
    customer: str
    cents: int


def test_prepared_sets_and_extremes_use_saved_keys() -> None:
    orders = [Order(1, "a", 9), Order(2, "a", 9), Order(3, "b", 7), Order(4, "c", 2)]
    right_rows = [Order(5, "a", 99), Order(6, "d", 3)]
    selections: list[int] = []

    def customer(row: Order) -> str:
        selections.append(row.id)
        return row.customer

    def total(row: Order) -> int:
        return row.cents

    ready = wings.prepare(orders, customer, total)
    right = wings.prepare(right_rows, customer)
    query = wings.query(ready)
    smallest = query.min_by(total)
    assert_type(smallest, Order)
    assert smallest is orders[3]
    assert query.max_by(total) is orders[0]
    assert query.skip(1).max_by(total) is orders[1]
    assert query.intersect(right, key=customer).select(customer).to_list() == ["a"]
    assert query.except_(right, key=customer).select(customer).to_list() == ["b", "c"]
    assert [row.id for row in query.union(right, key=customer)] == [1, 3, 4, 6]
    assert query.intersect_by(["c", "a", "a"], key=customer).select(
        customer
    ).to_list() == ["a", "c"]
    assert query.except_by(["a", "d"], key=customer).select(customer).to_list() == [
        "b",
        "c",
    ]
    assert query.to_lookup(customer, total) == {"a": (9, 9), "b": (7,), "c": (2,)}
    assert selections == [1, 2, 3, 4, 5, 6]


def test_short_terminals_and_defaults_are_distinct_from_falsey_values() -> None:
    empty = wings.empty()
    assert empty.last_or_default(0) == 0
    assert empty.single_or_default(False) is False
    assert empty.element_at_or_default(4, "") == ""
    assert wings.query([None]).single_or_default(3) is None
    assert wings.query([None]).last_or_default(3) is None
    assert wings.query([0, 5]).element_at_or_default(-1, None) is None
    assert wings.query([0, 5]).element_at_or_default(1, None) == 5
    with pytest.raises(ValueError, match="more than one"):
        wings.query([1, 1]).single_or_default(0)
    with pytest.raises(ValueError, match="empty"):
        empty.min_by(lambda row: row)
    assert wings.query([1, 2, 3]).reduce(add) == 6


def test_generation_count_probe_and_streaming_tails() -> None:
    assert wings.range(4, 3).to_list() == [4, 5, 6]
    assert wings.repeat(None, 3).to_list() == [None] * 3
    assert wings.repeat(0, 2**65).count() == 2**65
    assert wings.sequence(5, 1, -2).to_list() == [5, 3, 1]
    assert wings.sequence(4, 1, -2).to_list() == [4, 2]
    assert wings.sequence(4, 4, 0).to_list() == [4]
    assert wings.sequence(
        Decimal("0"), Decimal("0.3"), Decimal("0.1")
    ).last() == Decimal("0.3")
    assert wings.infinite_sequence(1, 3).take(4).to_list() == [1, 4, 7, 10]
    assert wings.infinite_sequence(1, 1).skip_last(2).take(3).to_list() == [1, 2, 3]
    assert wings.range(4, 5).take_last(2).index().to_list() == [(0, 7), (1, 8)]
    assert wings.range(4, 5).skip_last(2).try_count() == 3
    assert wings.range(4, 5).take_last(2).reverse().try_count() == 2
    assert wings.range(4, 5).take_while(lambda row: row < 7).try_count() is None
    with pytest.raises(ValueError):
        wings.sequence(2, 0, 1)
    with pytest.raises(ValueError):
        wings.range(0, -1)

    read: list[int] = []

    def items() -> Iterator[int]:
        for item in range(10):
            read.append(item)
            yield item

    query = wings.query(items())
    assert query.try_count() is None
    assert query.take_last(0).to_list() == []
    assert read == []
    assert query.skip_last(2).take(1).single() == 0
    assert read == [0, 1, 2]


def test_lookup_runtime_cast_and_three_way_zip() -> None:
    rows = wings.query([("x", 1), ("y", 2), ("x", 3)])
    assert rows.to_lookup(lambda row: row[0], lambda row: row[1]) == {
        "x": (1, 3),
        "y": (2,),
    }
    assert rows.to_dict(lambda row: row[1], lambda row: row[0]) == {
        1: "x",
        2: "y",
        3: "x",
    }
    assert wings.query([1]).zip("ab", [True, False]).to_list() == [(1, "a", True)]
    mixed: list[object] = [1, "2", 3]
    checked = wings.query(mixed).cast(int)
    assert_type(checked, wings.Query[int])
    assert checked.first() == 1
    with pytest.raises(TypeError, match="Expected int"):
        checked.to_list()
    assert sorted(wings.range(1, 5).shuffle(Random(5))) == [1, 2, 3, 4, 5]
    assert wings.query([Decimal("0.1"), Decimal("0.2")]).average() == Decimal("0.15")
    assert wings.query([Fraction(1, 3), Fraction(2, 3)]).average() == Fraction(1, 2)


@pytest.mark.skipif(
    find_spec("_papilio_wings_native") is None,
    reason="Wings native companion is not installed",
)
def test_sets_and_extremes_dispatch_to_the_prepared_kernels(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    native = import_module("_papilio_wings_native")
    visited: set[str] = set()

    def watch(name: str) -> None:
        actual = cast(Callable[..., object], getattr(native, name))

        def checked(*args: object) -> object:
            visited.add(name)
            return actual(*args)

        monkeypatch.setattr(native, name, checked)

    for name in ("set_prepared", "prepared_extreme"):
        watch(name)

    rows = [Order(1, "α", 9), Order(2, "α", 9), Order(3, "β", 5)]
    right = [Order(4, "β", 5), Order(5, "δ", 8)]

    def key(row: Order) -> tuple[str, int]:
        return row.customer, row.cents

    query = wings.query(wings.prepare(rows, key))
    other = wings.prepare(right, key)
    assert query.min_by(key) is rows[0]
    assert query.skip(1).min_by(key) is rows[1]
    assert query.max_by(key) is rows[2]
    assert query.union(other, key=key).to_list() == [rows[0], rows[2], right[1]]
    assert query.intersect(other, key=key).to_list() == [rows[2]]
    assert query.except_(other, key=key).min_by(key) is rows[0]
    assert visited == {"set_prepared", "prepared_extreme"}
