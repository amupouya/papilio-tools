from datetime import date
from importlib import import_module
from typing import Protocol, cast


class _LunarDate(Protocol):
    @property
    def year(self) -> int: ...

    @property
    def month(self) -> int: ...

    @property
    def day(self) -> int: ...

    @property
    def is_leap_month(self) -> bool: ...

    def to_solar_date(self) -> date: ...


class _Calendar(Protocol):
    def __call__(
        self, year: int, month: int, day: int, leap_month: bool, /
    ) -> _LunarDate: ...
    def from_solar_date(self, year: int, month: int, day: int, /) -> _LunarDate: ...


class _Native(Protocol):
    @property
    def LunarDate(self) -> _Calendar: ...


_calendar = cast(_Native, import_module("lunardate")).LunarDate
_FIRST_DAY = _calendar(1900, 1, 1, False).to_solar_date()
_LAST_DAY = _calendar(2099, 12, 30, False).to_solar_date()


def from_date(value: date, /) -> _LunarDate:
    """Return lunar fields and their leap-month flag within the native range."""
    if not _FIRST_DAY <= value <= _LAST_DAY:
        raise ValueError(f"Expected a Gregorian date in {_FIRST_DAY}..{_LAST_DAY}.")
    return _calendar.from_solar_date(value.year, value.month, value.day)


def to_date(year: int, month: int, day: int, /, *, leap_month: bool = False) -> date:
    """Convert lunar fields to a Gregorian date."""
    return _calendar(year, month, day, leap_month).to_solar_date()
