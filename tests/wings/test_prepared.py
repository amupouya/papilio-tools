from collections.abc import Callable
from dataclasses import dataclass
from importlib import import_module
from importlib.util import find_spec
from typing import assert_type, cast

import pytest

from papilio_tools import wings


@dataclass(slots=True)
class Order:
    id: int
    customer: str
    cents: int


def test_preparation_reads_each_selector_once_and_keeps_model_identity() -> None:
    orders = [
        Order(1, "b", 50),
        Order(2, "a", 70),
        Order(3, "a", 10),
        Order(4, "a", 70),
    ]
    reads: list[tuple[str, int]] = []

    def customer(row: Order) -> str:
        reads.append(("customer", row.id))
        return row.customer

    def amount(row: Order) -> int:
        reads.append(("cents", row.id))
        return row.cents

    ready = wings.prepare(iter(orders), customer, amount, customer)
    assert_type(ready, wings.Prepared[Order])
    expected_reads = [
        (field, row.id) for row in orders for field in ("customer", "cents")
    ]
    assert reads == expected_reads

    query = wings.query(ready)
    selected = query.where(lambda row: row.id != 1)
    ordered = selected.order_by(customer).then_by(amount, descending=True)
    assert_type(ordered, wings.Ordered[Order])
    assert [row.id for row in ordered] == [2, 4, 3]
    assert ordered.first() is orders[1]
    assert ordered.select(amount).to_list() == [70, 70, 10]
    assert ordered.take(2).distinct(key=amount).to_list() == [orders[1]]

    orders[1].cents = 1
    assert ordered.select(amount).to_list() == [70, 70, 10]
    assert query.count_by(customer).to_list() == [("b", 1), ("a", 3)]
    groups = query.group_by(customer)
    assert_type(groups, wings.Query[wings.Group[str, Order]])
    assert [(group.key, group.items) for group in groups] == [
        ("b", (orders[0],)),
        ("a", tuple(orders[1:])),
    ]
    assert query.aggregate_by(customer, lambda _: 0, lambda n, _: n + 1).to_list() == [
        ("b", 1),
        ("a", 3),
    ]
    assert reads == expected_reads


def test_cached_keys_keep_python_equality_and_null_ordering() -> None:
    rows: list[object] = ["A", b"A", None, float("nan"), 1, 1.0]
    calls = 0

    def key(row: object) -> object:
        nonlocal calls
        calls += 1
        return row

    ready = wings.prepare(rows, key)
    query = wings.query(ready)
    groups = query.group_by(key).to_list()
    assert len(groups) == 5
    assert groups[0].key == "A" and groups[1].key == b"A"
    assert groups[2].key is None
    assert groups[-1].items == (1, 1.0)
    assert calls == len(rows)

    def maybe(row: int) -> int | None:
        return None if row == 1 else row

    nullable = wings.query(wings.prepare([1, 2], maybe))
    with pytest.raises(TypeError):
        nullable.order_by(maybe).to_list()  # pyright: ignore[reportArgumentType]


def test_composite_joins_use_cached_values_and_preserve_rows() -> None:
    left = [("a", None, 1), ("a", "mint", 2), ("z", None, 3)]
    right = [("a", None, 4), ("a", None, 5), ("a", "mint", 6), ("q", None, 7)]
    calls = 0

    def key(row: tuple[str, str | None, int]) -> tuple[str, str | None]:
        nonlocal calls
        calls += 1
        return row[0], row[1]

    lhs = wings.query(wings.prepare(left, key))
    rhs = wings.prepare(right, key)
    first, *rest = lhs.join(rhs, left_key=key, right_key=key, how="full").to_list()
    assert first[0] is left[0] and first[1] is right[0]
    assert rest == [
        (left[0], right[1]),
        (left[1], right[2]),
        (left[2], None),
        (None, right[3]),
    ]
    assert [
        (row[2], [match[2] for match in matches])
        for row, matches in lhs.group_join(rhs, left_key=key, right_key=key)
    ] == [(1, [4, 5]), (2, [6]), (3, [])]
    assert calls == len(left) + len(right)


@pytest.mark.skipif(
    find_spec("_papilio_wings_native") is None,
    reason="Wings native companion is not installed",
)
def test_native_prepared_queries_execute_the_multicolumn_kernels(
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

    for name in (
        "prepared_order",
        "prepared_group",
        "prepared_distinct",
        "prepared_count",
        "join_prepared",
    ):
        watch(name)

    rows = [Order(1, "β", 5), Order(2, "α", 7), Order(3, "α", 7), Order(4, "α", 11)]

    def code(row: Order) -> tuple[str, int]:
        return row.customer, row.cents

    def amount(row: Order) -> int:
        return row.cents

    ready = wings.prepare(rows, code, amount)
    query = wings.query(ready).where(lambda row: row.id != 1)
    ordered = query.order_by(code, descending=True).then_by(amount)
    assert ordered.to_list() == [rows[3], rows[1], rows[2]]
    assert ordered.group_by(code).first().items == (rows[3],)
    assert ordered.distinct(key=code).to_list() == [rows[3], rows[1]]
    assert query.count_by(code).to_list() == [(("α", 7), 2), (("α", 11), 1)]
    assert query.join(ready, left_key=code, right_key=code).count() == 5
    assert visited == {
        "prepared_order",
        "prepared_group",
        "prepared_distinct",
        "prepared_count",
        "join_prepared",
    }
