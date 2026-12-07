from datetime import date
from importlib import import_module
from re import compile
from typing import Literal, NamedTuple, Protocol, cast

from ..text import ascii_digits

Calendar = Literal["hebrew", "saka", "islamic", "julian", "coptic"]
_MODULES = {
    "hebrew": "hebrew",
    "saka": "indian_civil",
    "islamic": "islamic",
    "julian": "julian",
    "coptic": "coptic",
}
_DATE_FIELDS = compile(r"([+-]?[0-9]{1,6})([-/])([0-9]{1,2})\2([0-9]{1,2})")


class CalendarDay(NamedTuple):
    year: int
    month: int
    day: int


class _Converter(Protocol):
    def from_gregorian(
        self, year: int, month: int, day: int, /
    ) -> tuple[int, int, int]: ...
    def to_gregorian(
        self, year: int, month: int, day: int, /
    ) -> tuple[int, int, int]: ...


class CivilCalendar:
    """Reuse the selected Convertdate calendar's conversion functions."""

    def __init__(self, calendar: Calendar, /) -> None:
        self._name = calendar
        native = import_module(f"convertdate.{_MODULES[calendar]}")
        self._converter = cast(_Converter, native)

    def from_date(self, value: date, /) -> CalendarDay:
        fields = self._converter.from_gregorian(value.year, value.month, value.day)
        return CalendarDay(*fields)

    def to_date(self, year: int, month: int, day: int, /) -> date:
        fields = self._converter.to_gregorian(year, month, day)
        result = date(*fields)
        if self.from_date(result) != (year, month, day):
            raise ValueError(f"Invalid {self._name} date: {year}/{month}/{day}.")
        return result

    def parse(self, value: str, /) -> date:
        normalized = ascii_digits(value.strip())
        fields = _DATE_FIELDS.fullmatch(normalized)
        if fields is None:
            raise ValueError(
                "Expected a date in year-month-day or year/month/day order."
            )
        return self.to_date(int(fields[1]), int(fields[3]), int(fields[4]))

    def format(self, value: date, /) -> str:
        year, month, day = self.from_date(value)
        return f"{year:04d}-{month:02d}-{day:02d}"
