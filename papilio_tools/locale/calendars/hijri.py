from datetime import date

from hijridate import Gregorian, Hijri

from ..text import ascii_digits


def parse(value: str, /) -> date:
    """Read an Umm al-Qura date in year-month-day or year/month/day order."""
    normalized = ascii_digits(value.strip()).replace("/", "-")
    return Hijri.fromisoformat(normalized).to_gregorian()


def from_date(value: date, /) -> Hijri:
    """Return the native Umm al-Qura date, including its month and day names."""
    return Gregorian.fromdate(value).to_hijri()


def to_date(year: int, month: int, day: int, /) -> date:
    return Hijri(year, month, day).to_gregorian()


def format(value: date, /) -> str:
    """Display an Umm al-Qura date in ISO field order."""
    return from_date(value).isoformat()
