from datetime import date
from importlib import import_module
from typing import Protocol, cast

from ..text import ascii_digits

_PATTERN = "%-K%-y年%m月%d日"


class _EraDate(Protocol):
    def to_date(self) -> date: ...
    def strftime(self, pattern: str, /) -> str: ...


class _EraCalendar(Protocol):
    def from_date(self, value: date, /) -> _EraDate: ...
    def strptime(self, value: str, pattern: str, /) -> list[_EraDate]: ...


class _Native(Protocol):
    @property
    def EraDate(self) -> _EraCalendar: ...


_calendar = cast(_Native, import_module("japanera")).EraDate


def parse(value: str, /, *, pattern: str = _PATTERN) -> date:
    """Read an era date without guessing between multiple matching eras."""
    normalized = ascii_digits(value.strip())
    matches = _calendar.strptime(normalized, pattern)
    if len(matches) != 1:
        raise ValueError(f"{value!r} does not identify a unique Japanese era date.")
    return matches[0].to_date()


def format(value: date, /, *, pattern: str = _PATTERN) -> str:
    return _calendar.from_date(value).strftime(pattern)
