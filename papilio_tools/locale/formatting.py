from collections.abc import Sequence
from datetime import UTC, timedelta, tzinfo
from datetime import date as Date
from datetime import datetime as DateTime
from datetime import time as Time
from decimal import Decimal
from zoneinfo import ZoneInfo

from babel.core import Locale as BabelLocale
from babel.dates import format_interval, format_time
from babel.lists import format_list
from babel.numbers import NumberFormatError, parse_decimal
from babel.support import Format
from babel.units import format_unit

from .text import ascii_digits

Number = int | float | Decimal


class Locale:
    """Format and parse values with one explicit locale and display timezone."""

    def __init__(
        self,
        tag: str,
        /,
        *,
        timezone: str | tzinfo | None = None,
        numbering_system: str = "latn",
    ) -> None:
        self._locale = BabelLocale.parse(tag.replace("_", "-"), sep="-")
        zone = ZoneInfo(timezone) if isinstance(timezone, str) else timezone
        self._format = Format(self._locale, zone, numbering_system=numbering_system)

    def decimal(self, value: Number, /) -> str:
        return self._format.decimal(value)

    def parse_decimal(self, value: str, /) -> Decimal:
        """Parse a finite decimal with the locale's expected separators."""
        normalized = ascii_digits(value)
        number = parse_decimal(
            normalized,
            locale=self._locale,
            strict=True,
            numbering_system=self._format.numbering_system,
        )
        if not number.is_finite():
            raise NumberFormatError("Expected a finite decimal number.")
        return number

    def currency(self, value: Number, currency: str, /) -> str:
        return self._format.currency(value, currency)

    def percent(self, value: Number, /) -> str:
        return self._format.percent(value)

    def date(self, value: Date, /, *, style: str = "medium") -> str:
        return self._format.date(value, format=style)

    def datetime(self, value: DateTime, /, *, style: str = "medium") -> str:
        if value.utcoffset() is None:
            raise ValueError("A timezone-aware datetime is required.")
        return self._format.datetime(value, format=style)

    def time(self, value: Time, /, *, style: str = "medium") -> str:
        """Display a wall-clock time without a date-dependent zone conversion."""
        return format_time(value, format=style, locale=self._locale)

    def date_range(self, start: Date, end: Date, /, *, skeleton: str = "yMMMd") -> str:
        """Format an ordered date interval using the locale's range patterns."""
        if end < start:
            raise ValueError("The end date must be on or after the start.")
        return format_interval(start, end, skeleton, locale=self._locale)

    def datetime_range(
        self, start: DateTime, end: DateTime, /, *, skeleton: str | None = None
    ) -> str:
        """Display an interval between two aware instants in the display timezone."""
        if start.utcoffset() is None or end.utcoffset() is None:
            raise ValueError("Timezone-aware datetimes are required.")
        if end.astimezone(UTC) < start.astimezone(UTC):
            raise ValueError("The end instant must be on or after the start.")
        return format_interval(
            start, end, skeleton, tzinfo=self._format.tzinfo, locale=self._locale
        )

    def relative(self, value: timedelta, /) -> str:
        """Display a duration relative to a reference instant."""
        return self._format.timedelta(value, add_direction=True)

    def unit(self, value: Number, unit: str, /) -> str:
        return format_unit(
            value,
            unit,
            locale=self._locale,
            numbering_system=self._format.numbering_system,
        )

    def list(self, values: Sequence[str], /) -> str:
        return format_list(values, locale=self._locale)
