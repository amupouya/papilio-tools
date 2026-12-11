from dataclasses import dataclass
from typing import assert_type

import pytest

from papilio_tools.validators import BatchResult, match_batch


@dataclass(frozen=True)
class Role:
    slug: str
    label: str


@dataclass(frozen=True)
class MissingRole:
    loc: tuple[str, int]
    key: str


def test_batch_preserves_request_order_and_builds_typed_errors() -> None:
    reader = Role("read", "Reader")
    writer = Role("write", "Writer")
    unused = Role("admin", "Admin")
    requested = iter(("write", "bad", "read", "write", "bad", "other"))
    rows = iter((reader, writer, unused))
    result = match_batch(
        requested,
        rows,
        key=lambda role: role.slug,
        error=lambda index, slug: MissingRole(("role_slugs", index), slug),
    )
    assert_type(result, BatchResult[Role, MissingRole])
    assert result.items == (writer, reader)
    assert result.items[0] is writer
    assert result.errors == (
        MissingRole(("role_slugs", 1), "bad"),
        MissingRole(("role_slugs", 5), "other"),
    )
    assert not list(requested)
    assert not list(rows)


def test_batch_can_keep_each_input_position_and_uses_last_matching_row() -> None:
    first = ("a", 1)
    last = ("a", 2)
    result = match_batch(
        ("a", "missing", "a", "missing"),
        (first, last),
        key=lambda row: row[0],
        error=lambda index, key: (index, key),
        deduplicate=False,
    )
    assert result.items == (last, last)
    assert result.errors == ((1, "missing"), (3, "missing"))


def test_all_missing_is_a_normal_result_and_default_errors_hide_keys() -> None:
    rows: list[Role] = []
    result = match_batch(("secret_key",), rows, key=lambda role: role.slug)
    assert_type(result, BatchResult[Role, ValueError])
    assert result.items == ()
    (error,) = result.errors
    assert isinstance(error, ValueError)
    assert "index 0" in str(error)
    assert "secret_key" not in str(error)


def test_batch_handles_empty_requests_and_falsey_keys_without_errors() -> None:
    def unexpected_error(index: int, key: int) -> ValueError:
        pytest.fail(f"Unexpected missing key {key} at {index}")

    rows = ((0, ""),)
    result = match_batch((0,), rows, key=lambda row: row[0], error=unexpected_error)
    assert result.items == rows
    assert result.errors == ()

    empty = match_batch((), rows, key=lambda row: row[0], error=unexpected_error)
    assert empty.items == ()
    assert empty.errors == ()


def test_batch_calls_selector_once_per_row_and_propagates_callback_errors() -> None:
    seen: list[Role] = []
    reader = Role("read", "Reader")
    writer = Role("write", "Writer")

    def key(role: Role) -> str:
        seen.append(role)
        return role.slug

    def error(index: int, slug: str) -> MissingRole:
        raise RuntimeError(f"{index}: {slug}")

    with pytest.raises(RuntimeError, match="1: missing"):
        match_batch(("read", "missing"), (reader, writer), key=key, error=error)
    assert seen == [reader, writer]


def test_batch_can_match_composite_keys_without_an_id_field() -> None:
    keys = (("org-a", "editor"), ("org-b", "editor"), ("org-a", "viewer"))
    rows = (("org-a", "viewer", 23), ("org-a", "editor", 14))

    result = match_batch(
        keys,
        rows,
        key=lambda row: (row[0], row[1]),
        error=lambda index, key: {"index": index, "tenant": key[0], "role": key[1]},
    )

    assert result.items == (rows[1], rows[0])
    assert result.errors == ({"index": 1, "tenant": "org-b", "role": "editor"},)


def test_batch_counts_none_as_a_matching_row_when_the_selector_maps_it() -> None:
    rows: tuple[str | None, ...] = ("present", None)
    result = match_batch(
        ("placeholder",),
        rows,
        key=lambda row: "placeholder" if row is None else row,
    )
    assert result.items == (None,)
    assert result.errors == ()
