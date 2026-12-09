from collections.abc import Iterator
from itertools import count
from operator import add
from typing import TypeGuard, assert_type

import pytest

from papilio_tools import seq


def test_pipeline_is_lazy_and_does_not_read_past_take() -> None:
    seen: list[int] = []

    def source() -> Iterator[int]:
        for item in count():
            seen.append(item)
            yield item

    stream = source()
    rows = seq.iter(stream)
    ready = rows.filter(lambda row: row % 2 == 0)
    batches = ready.map(str).take(3).chunk(2)
    assert seen == []
    assert batches.to_list() == [("0", "2"), ("4",)]
    assert seen == [0, 1, 2, 3, 4]
    assert next(stream) == 5


def test_replayability_follows_the_source_and_each_run_has_its_own_state() -> None:
    values = seq.iter([1, 1, 2, 1]).unique()
    left, right = iter(values), iter(values)
    assert next(left) == next(right) == 1
    assert list(left) == list(right) == [2]
    assert values.to_list() == [1, 2]

    stream = iter([1, 2])
    once = seq.iter(stream)
    assert once.first() == 1
    assert once.to_list() == [2]
    assert once.to_list() == []


def test_transformations_preserve_types_and_falsey_values() -> None:
    values: list[int | str | None] = [None, 0, "a", 3, ""]
    compact = seq.iter(values).compact()
    assert_type(compact, seq.Seq[int | str])
    assert compact.to_tuple() == (0, "a", 3, "")

    def is_int(value: int | str) -> TypeGuard[int]:
        return isinstance(value, int)

    filtered = compact.filter(is_int)
    assert_type(filtered, seq.Seq[int])
    assert filtered.map(str).to_list() == ["0", "3"]
    nested = filtered.flat_map(lambda value: (value, -value))
    assert nested.to_list() == [0, 0, 3, -3]
    assert seq.iter([[1], [], [2, 3]]).flatten().to_list() == [1, 2, 3]


def test_short_circuit_terminals_and_explicit_empty_default() -> None:
    source = iter([0, 1, 0, 2])
    assert seq.iter(source).any()
    assert next(source) == 0
    assert seq.iter(source).all()

    empty: list[int] = []
    values = seq.iter(empty)
    assert values.first() is None
    assert values.last(default="missing") == "missing"
    assert values.count() == 0
    assert seq.iter(count()).take(10).count() == 10
    assert values.reduce(add, 10) == 10
    assert seq.iter([0, 1]).first(default=2) == 0
    assert seq.iter([1, 0]).last(default=2) == 0


def test_iterable_composition_uses_python_boundaries() -> None:
    values = seq.iter(range(6)).skip(1).skip_while(lambda value: value < 2)
    limit = values.take_while(lambda value: value < 5)
    joined = limit.reject(lambda value: value == 3).concat([8])
    assert joined.scan(add).to_list() == [2, 6, 14]
    assert joined.enumerate(10).to_list() == [(10, 2), (11, 4), (12, 8)]
    assert joined.zip("xy").to_list() == [(2, "x"), (4, "y")]
    with pytest.raises(ValueError):
        joined.zip("xy", strict=True).to_list()

    source = iter([1])
    assert seq.iter(source).take(0).to_list() == []
    assert next(source) == 1
    with pytest.raises(ValueError, match="nonnegative"):
        values.take(-1)
    with pytest.raises(ValueError, match="nonnegative"):
        values.skip(-1)


def test_batches_and_windows_have_different_tail_and_overlap_rules() -> None:
    assert list(seq.chunk(range(5), 2)) == [(0, 1), (2, 3), (4,)]
    empty: list[int] = []
    assert list(seq.chunk(empty, 2)) == []
    assert list(seq.windowed(range(4), 2)) == [(0, 1), (1, 2), (2, 3)]
    assert seq.iter(range(4)).windowed(3).to_list() == [(0, 1, 2), (1, 2, 3)]
    assert list(seq.windowed(range(2), 1)) == [(0,), (1,)]
    assert list(seq.windowed(range(2), 3)) == []
    assert seq.iter(count()).windowed(3).take(2).to_list() == [(0, 1, 2), (1, 2, 3)]
    with pytest.raises(ValueError, match="positive"):
        seq.chunk([1], 0)
    with pytest.raises(ValueError, match="positive"):
        seq.iter([1]).windowed(0)


def test_unique_and_merge_preserve_first_occurrence_and_tie_order() -> None:
    rows = [[1], [1, 2], [2], [1], [3, 4]]
    assert list(seq.unique(rows, key=len)) == [[1], [1, 2]]
    with pytest.raises(TypeError, match="unhashable"):
        list(seq.unique(rows))

    left = [(1, "a"), (2, "b"), (2, "c")]
    right = [(1, "d"), (2, "e")]
    merged = seq.merge_sorted(left, right, key=lambda row: row[0])
    assert list(merged) == [(1, "a"), (1, "d"), (2, "b"), (2, "c"), (2, "e")]
    descending = seq.merge_sorted([5, 1], [4, 1], reverse=True)
    assert list(descending) == [5, 4, 1, 1]
    infinite = seq.merge_sorted(count(0, 2), count(1, 2))
    assert seq.iter(infinite).take(5).to_list() == [0, 1, 2, 3, 4]
