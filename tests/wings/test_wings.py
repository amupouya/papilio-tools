from collections.abc import Iterator
from dataclasses import dataclass
from operator import add
from typing import assert_type

import pytest

from papilio_tools import wings


@dataclass(frozen=True, slots=True)
class Order:
    id: int
    customer: str | None
    total: int


def test_typed_model_pipeline_is_lazy_and_preserves_a_one_pass_source() -> None:
    seen: list[int] = []

    def orders() -> Iterator[Order]:
        for value in range(10):
            seen.append(value)
            yield Order(value, "a", value * 100)

    source = orders()
    ids = (
        wings.query(source)
        .where(lambda row: row.total >= 500)
        .select(lambda row: row.id)
    )
    assert_type(ids, wings.Query[int])
    assert seen == []
    assert ids.take(2).to_list() == [5, 6]
    assert seen == list(range(7))
    assert next(source).id == 7


def test_ordering_and_global_groups_remain_stable() -> None:
    orders = [
        Order(1, "a", 9),
        Order(2, "b", 7),
        Order(3, "a", 9),
        Order(4, "a", 2),
    ]
    source = wings.query(orders)
    groups = source.group_by(lambda row: row.customer)
    assert_type(groups, wings.Query[wings.Group[str | None, Order]])
    assert [(group.key, [row.id for row in group]) for group in groups] == [
        ("a", [1, 3, 4]),
        ("b", [2]),
    ]
    ordered = source.order_by(lambda row: row.customer or "").then_by(
        lambda row: row.total, descending=True
    )
    assert ordered.select(lambda row: row.id).to_list() == [1, 3, 4, 2]
    assert ordered.select(lambda row: row.id).to_list() == [1, 3, 4, 2]


def test_keyed_aggregation_does_not_require_a_group_list() -> None:
    orders = wings.query([Order(1, "a", 9), Order(2, "b", 7), Order(3, "a", 3)])
    seeds: list[str | None] = []

    def seed(customer: str | None) -> int:
        seeds.append(customer)
        return 0

    totals = orders.aggregate_by(
        lambda row: row.customer, seed, lambda total, row: total + row.total
    )
    assert seeds == []
    assert totals.to_list() == [("a", 12), ("b", 7)]
    assert seeds == ["a", "b"]
    assert orders.count_by(lambda row: row.customer).to_list() == [("a", 2), ("b", 1)]


def test_join_preserves_matches_and_unmatched_rows() -> None:
    orders = wings.query([Order(1, "a", 9), Order(2, None, 7), Order(3, "z", 4)])
    customers: list[str | None] = ["a", "a", None, "b"]
    joined = orders.join(
        customers,
        left_key=lambda row: row.customer,
        right_key=lambda value: value,
        how="full",
    )
    assert joined.select(
        lambda pair: (pair[0].id if pair[0] else None, pair[1])
    ).to_list() == [
        (1, "a"),
        (1, "a"),
        (2, None),
        (3, None),
        (None, None),
        (None, "b"),
    ]
    grouped = orders.group_join(
        customers, left_key=lambda row: row.customer, right_key=lambda value: value
    )
    assert [(row.id, values) for row, values in grouped] == [
        (1, ("a", "a")),
        (2, ()),
        (3, ()),
    ]


def test_set_operations_and_terminals() -> None:
    left = wings.query([3, 1, 3, 2])
    assert left.union([1, 4, 4]).to_list() == [3, 1, 2, 4]
    assert left.intersect([2, 3]).to_list() == [3, 2]
    assert left.except_([2, 3]).single() == 1
    assert left.sequence_equal([3, 1, 3, 2])
    assert not left.sequence_equal([3, 1, 3])
    assert left.aggregate(10, add) == 19
    assert left.sum() == 9
    assert left.average() == 2.25

    values: list[int] = []
    empty = wings.query(values)
    assert not empty.any() and empty.first_or_default() is None
    assert empty.default_if_empty(0).single() == 0
    assert wings.query([0]).any()
    with pytest.raises(ValueError, match="empty"):
        empty.first()
    with pytest.raises(ValueError, match="more than one"):
        left.single()
    with pytest.raises(IndexError):
        left.element_at(10)
    with pytest.raises(ValueError, match="Duplicate key"):
        left.to_dict(lambda item: item)
