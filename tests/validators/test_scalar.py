import re
from dataclasses import dataclass
from decimal import Decimal
from typing import assert_type

import pytest

from papilio_tools.validators import (
    ensure,
    in_range,
    matches,
    not_blank,
    not_empty,
    not_none,
    one_of,
    validate,
)


@dataclass(frozen=True)
class Role:
    name: str


class InvalidRole(Exception):
    pass


def test_not_none_preserves_falsey_values_and_narrows_type() -> None:
    def find_role() -> Role | None:
        return Role("editor")

    role = find_role()
    result = not_none(role)
    assert_type(result, Role)
    assert result is role
    assert not_none(0) == 0
    assert not_none(False) is False
    assert not_none("") == ""
    with pytest.raises(ValueError, match="must not be None"):
        not_none(None)


def test_not_empty_preserves_container_and_differs_from_not_blank() -> None:
    patch: dict[str, bool] = {"active": False}
    changes = not_empty(patch)
    assert_type(changes, dict[str, bool])
    assert changes is patch
    assert not_empty("  ") == "  "
    assert not_blank("  editor  ") == "  editor  "

    empty_items: list[str] = []
    with pytest.raises(ValueError, match="Supply at least one role"):
        not_empty(empty_items, error="Supply at least one role")
    for blank in ("", " \t\n", "\u2003"):
        with pytest.raises(ValueError, match="must not be blank"):
            not_blank(blank)


def test_not_empty_uses_length_instead_of_truthiness() -> None:
    class DisabledValues(list[int]):
        def __bool__(self) -> bool:
            return False

    values = DisabledValues([0])
    assert not values
    result = not_empty(values)
    assert_type(result, DisabledValues)
    assert result is values


def test_custom_predicate_and_error_factory_run_only_as_needed() -> None:
    calls: list[str] = []
    failure = InvalidRole("A role must have a name")

    def predicate(role: Role) -> bool:
        calls.append("check")
        return bool(role.name)

    def error() -> InvalidRole:
        calls.append("error")
        return failure

    role = Role("editor")
    checked = validate(role, predicate, error=error)
    assert_type(checked, Role)
    assert checked is role
    assert calls == ["check"]
    with pytest.raises(InvalidRole) as raised:
        validate(Role(""), predicate, error=error)
    assert raised.value is failure
    assert calls == ["check", "check", "error"]


def test_ensure_supports_a_cross_field_rule_and_a_ready_exception() -> None:
    def check_window(start: int, end: int) -> None:
        error = InvalidRole("Start must precede end")
        ensure(start < end, error=error)

    check_window(1, 2)
    with pytest.raises(InvalidRole, match="Start must precede end"):
        check_window(2, 1)

    failure = InvalidRole("Blocked")
    with pytest.raises(InvalidRole) as raised:
        ensure(False, error=failure)
    assert raised.value is failure


def test_predicate_exceptions_are_not_replaced() -> None:
    def predicate(value: str) -> bool:
        raise LookupError(value)

    def unexpected_error() -> InvalidRole:
        pytest.fail("The configured error should not run")

    with pytest.raises(LookupError, match="original"):
        validate("original", predicate, error=unexpected_error)


def test_range_is_inclusive_and_preserves_a_non_float_value() -> None:
    amount = Decimal("2.50")
    minimum = Decimal("0.00")
    maximum = Decimal("2.50")
    checked = in_range(amount, minimum, maximum)
    assert_type(checked, Decimal)
    assert checked is amount
    assert in_range(0, 0, 10) == 0
    for outside in (-1, 11, float("nan")):
        with pytest.raises(ValueError, match="within the inclusive range"):
            in_range(outside, 0.0, 10.0)


def test_membership_and_regex_preserve_the_supplied_value() -> None:
    value = "EDITOR"
    assert one_of(value, ["ADMIN", "EDITOR"]) is value
    assert one_of(value, {"EDITOR": 2}) is value
    with pytest.raises(ValueError, match="allowed choice"):
        one_of("EDITOR", {"admin"})

    pattern = re.compile(r"[a-z]+", re.IGNORECASE)
    assert matches(value, pattern) is value
    assert matches("editor_1", r"[a-z]+_[0-9]+") == "editor_1"
    with pytest.raises(InvalidRole, match="Invalid name"):
        matches(
            "prefix-editor-suffix",
            r"editor",
            error=lambda: InvalidRole("Invalid name"),
        )
    with pytest.raises(re.error):
        matches(value, "[")


def test_validate_reports_the_first_csv_record_that_fails_a_custom_rule() -> None:
    records = (("editor", 10), ("reader", -2), ("other", -3))
    with pytest.raises(InvalidRole, match="Record 2: reader"):
        [
            validate(
                record,
                lambda value: value[1] > 0,
                error=lambda: InvalidRole(f"Record {index}: {record[0]}"),
            )
            for index, record in enumerate(records, start=1)
        ]
