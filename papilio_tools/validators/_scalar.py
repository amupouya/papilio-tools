import re
from collections.abc import Callable, Container, Sized
from typing import NoReturn, Protocol, Self, TypeAlias, TypeVar

_Value = TypeVar("_Value")
_Sized = TypeVar("_Sized", bound=Sized)
_Text = TypeVar("_Text", bound=str)
_Error: TypeAlias = str | Exception | Callable[[], Exception]


class _Ordered(Protocol):
    def __le__(self, other: Self, /) -> bool: ...


_Comparable = TypeVar("_Comparable", bound=_Ordered)


def _fail(error: _Error | None, default: str) -> NoReturn:
    if error is None:
        raise ValueError(default)
    if isinstance(error, str):
        raise ValueError(error)
    if isinstance(error, Exception):
        raise error
    raise error()


def ensure(condition: bool, *, error: _Error | None = None) -> None:
    """Raise if a condition is false."""
    if not condition:
        _fail(error, "Condition was not satisfied")


def validate(
    value: _Value,
    predicate: Callable[[_Value], bool],
    *,
    error: _Error | None = None,
) -> _Value:
    """Return value if the predicate accepts it."""
    if not predicate(value):
        _fail(error, "Value did not satisfy the predicate")
    return value


def not_none(value: _Value | None, *, error: _Error | None = None) -> _Value:
    """Return value unless it is None."""
    if value is None:
        _fail(error, "Value must not be None")
    return value


def not_empty(value: _Sized, *, error: _Error | None = None) -> _Sized:
    """Return a sized value with at least one element."""
    if len(value) == 0:
        _fail(error, "Value must not be empty")
    return value


def not_blank(value: _Text, *, error: _Error | None = None) -> _Text:
    """Return text containing at least one non-whitespace character."""
    if not value or value.isspace():
        _fail(error, "Text must not be blank")
    return value


def in_range(
    value: _Comparable,
    minimum: _Comparable,
    maximum: _Comparable,
    *,
    error: _Error | None = None,
) -> _Comparable:
    """Return value if it is between the inclusive bounds."""
    if not minimum <= value <= maximum:
        _fail(error, "Value must be within the inclusive range")
    return value


def one_of(
    value: _Value,
    choices: Container[object],
    *,
    error: _Error | None = None,
) -> _Value:
    """Return value if it is a member of choices."""
    if value not in choices:
        _fail(error, "Value must be an allowed choice")
    return value


def matches(
    value: _Text,
    pattern: str | re.Pattern[str],
    *,
    error: _Error | None = None,
) -> _Text:
    """Return text if the regex matches the entire value."""
    if re.fullmatch(pattern, value) is None:
        _fail(error, "Text must fully match the pattern")
    return value
