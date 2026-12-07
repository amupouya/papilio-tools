from datetime import date, datetime, tzinfo
from typing import Literal, Protocol, cast
from zoneinfo import ZoneInfo

from persiantools.digits import en_to_fa
from persiantools.jdatetime import JalaliDate, JalaliDateTime

from ..text import ascii_digits


class _Date(Protocol):
    def to_gregorian(self) -> date: ...
    def strftime(self, pattern: str, /, *, locale: str) -> str: ...


class _Calendar(Protocol):
    def __call__(self, value: date, /) -> _Date: ...
    def strptime(self, value: str, pattern: str, /, *, locale: str) -> _Date: ...


_calendar = cast(_Calendar, JalaliDate)


class _Timestamp(Protocol):
    def to_gregorian(self) -> datetime: ...
    def strftime(self, pattern: str, /, *, locale: str) -> str: ...


class _Clock(Protocol):
    def __call__(self, value: datetime, /) -> _Timestamp: ...
    def strptime(self, value: str, pattern: str, /, *, locale: str) -> _Timestamp: ...


_clock = cast(_Clock, JalaliDateTime)
_TIMESTAMP = "%Y/%m/%d %H:%M:%S%z"


def parse(
    value: str,
    /,
    *,
    pattern: str = "%Y/%m/%d",
    language: Literal["fa", "en"] = "fa",
) -> date:
    """Read a Jalali date and return a standard Python date."""
    normalized = ascii_digits(value.strip())
    return _calendar.strptime(normalized, pattern, locale=language).to_gregorian()


def format(
    value: date,
    /,
    *,
    pattern: str = "%Y/%m/%d",
    language: Literal["fa", "en"] = "fa",
    digits: Literal["fa", "en"] | None = None,
) -> str:
    """Display a Jalali date with explicit text and digit preferences."""
    result = _calendar(value).strftime(pattern, locale=language)
    return _with_digits(result, digits)


def parse_datetime(
    value: str,
    /,
    *,
    pattern: str = _TIMESTAMP,
    language: Literal["fa", "en"] = "fa",
) -> datetime:
    """Parse a Jalali date and time, preserving any explicit UTC offset."""
    normalized = ascii_digits(value.strip())
    return _clock.strptime(normalized, pattern, locale=language).to_gregorian()


def format_datetime(
    value: datetime,
    /,
    *,
    timezone: str | tzinfo | None = None,
    pattern: str = _TIMESTAMP,
    language: Literal["fa", "en"] = "fa",
    digits: Literal["fa", "en"] | None = None,
) -> str:
    """Display a Gregorian timestamp using the Jalali calendar."""
    if timezone is not None:
        if value.utcoffset() is None:
            raise ValueError("A timezone-aware datetime is required for conversion.")
        zone = ZoneInfo(timezone) if isinstance(timezone, str) else timezone
        value = value.astimezone(zone)
    result = _clock(value).strftime(pattern, locale=language)
    return _with_digits(result, digits)


def _with_digits(result: str, digits: Literal["fa", "en"] | None) -> str:
    if digits == "fa":
        return en_to_fa(result)
    if digits == "en":
        return ascii_digits(result)
    return result
