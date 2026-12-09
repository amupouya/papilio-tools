from __future__ import annotations

from array import array
from importlib.util import find_spec
from sys import modules

import pytest

from papilio_tools import wings

pytestmark = pytest.mark.skipif(
    find_spec("_papilio_wings_native") is None,
    reason="Wings native companion is not installed",
)


def test_packed_query_composes_native_results_without_copying_input() -> None:
    base = array("q", [3, 1, 3, 2])
    buffer: memoryview[int] = memoryview(base)
    query = wings.query(buffer)
    selection = query.distinct().order_by(descending=True)
    assert "_papilio_wings_native" in modules
    assert selection.to_list() == [3, 2, 1]
    assert [group.items for group in query.order_by().group_by()] == [
        (1,),
        (2,),
        (3, 3),
    ]
    base[1] = 4
    assert selection.to_list() == [4, 3, 2]


def test_packed_join_lifetime_sets_and_python_integer_semantics() -> None:
    ldata = array("q", [3, 1, 3, 2])
    rdata = array("q", [3, 4, 3])
    lview: memoryview[int] = memoryview(ldata)
    left = wings.query(lview).order_by()
    rview: memoryview[int] = memoryview(rdata)
    right = wings.query(rview)
    assert left.union(right).to_list() == [1, 2, 3, 4]
    assert left.intersect(right).to_list() == [3]
    assert left.except_(right).to_list() == [1, 2]
    assert left.join(right, how="full").to_list() == [
        (1, None),
        (2, None),
        (3, 3),
        (3, 3),
        (3, 3),
        (3, 3),
        (None, 4),
    ]
    cursor = iter(left.join(right))
    assert next(cursor) == (3, 3)
    del cursor
    assert left.join(right).count() == 4

    large = array("Q", [2**64 - 1, 1])
    large_view: memoryview[int] = memoryview(large)
    assert wings.query(large_view).sum() == 2**64
    assert wings.query(lview).join(wings.query(large_view)).to_list() == [(1, 1)]


def test_partially_consumed_join_releases_buffer_exports() -> None:
    ldata = array("q", [3, 3, 3])
    rdata = array("q", [3, 3])
    lview: memoryview[int] = memoryview(ldata)
    rview: memoryview[int] = memoryview(rdata)
    joined = wings.query(lview).join(wings.query(rview))
    cursor = iter(joined)
    assert next(cursor) == (3, 3)
    del cursor, joined, lview, rview
    ldata.append(4)
    rdata.append(5)


def test_strided_and_unaligned_views_keep_the_python_path() -> None:
    source = array("q", [3, 1, 2])
    assert wings.query(memoryview(source)[::-1]).to_list() == [2, 1, 3]
    raw = b"!" + source.tobytes()
    view = memoryview(raw)[1:].cast("q")
    assert wings.query(view).order_by().to_list() == [1, 2, 3]
