from collections.abc import Mapping, Sequence
from datetime import date, datetime, time, tzinfo
from importlib import import_module
from typing import Protocol, cast
from zoneinfo import ZoneInfo

from ..text import ascii_digits
from .timezone import Fold, localize


class _DateData(Protocol):
    @property
    def date_obj(self) -> datetime | None: ...

    @property
    def period(self) -> str | None: ...


class _Parser(Protocol):
    def get_date_data(self, value: str, /) -> _DateData: ...


class _Native(Protocol):
    def DateDataParser(
        self,
        *,
        languages: Sequence[str],
        region: str | None,
        settings: Mapping[str, object],
    ) -> _Parser: ...


_native = cast(_Native, import_module("dateparser"))


class Parser:
    """Parse human-readable dates in a specific language and optional region."""

    def __init__(
        self,
        language: str,
        /,
        *,
        region: str | None = None,
        timezone: str | tzinfo | None = None,
        relative_to: datetime | None = None,
    ) -> None:
        zone = ZoneInfo(timezone) if isinstance(timezone, str) else timezone
        parsers = ["absolute-time"]
        settings: dict[str, object] = {"STRICT_PARSING": True, "PARSERS": parsers}
        if relative_to is not None:
            if relative_to.utcoffset() is None:
                raise ValueError("The relative reference must include a timezone.")
            if zone is None:
                zone = relative_to.tzinfo
            settings["RELATIVE_BASE"] = relative_to.astimezone(zone)
            parsers.append("relative-time")
        self._zone = zone
        self._parser = _native.DateDataParser(
            languages=[language], region=region, settings=settings
        )
        self._clock = _native.DateDataParser(
            languages=[language],
            region=region,
            settings={
                "PARSERS": ["absolute-time"],
                "RELATIVE_BASE": datetime(2000, 1, 1),
                "RETURN_TIME_AS_PERIOD": True,
            },
        )

    def parse(self, value: str, /, *, fold: Fold | None = None) -> datetime:
        """Parse a complete date, or a relative expression with a reference."""
        parsed = self._read(value)
        if self._zone is None:
            return parsed
        if parsed.utcoffset() is not None:
            return parsed.astimezone(self._zone)
        return localize(parsed, self._zone, fold=fold)

    def parse_date(self, value: str, /) -> date:
        """Read a calendar day from human-readable text."""
        parsed = self._read(value)
        if self._zone is not None and parsed.utcoffset() is not None:
            parsed = parsed.astimezone(self._zone)
        return parsed.date()

    def parse_time(self, value: str, /) -> time:
        """Read the clock from a localized time or dated timestamp."""
        normalized = ascii_digits(value.strip())
        parsed = self._clock.get_date_data(normalized)
        if parsed.date_obj is None or parsed.period != "time":
            raise ValueError(f"Could not parse a clock time from {value!r}.")
        return parsed.date_obj.timetz()

    def _read(self, value: str, /) -> datetime:
        normalized = ascii_digits(value.strip())
        parsed = self._parser.get_date_data(normalized).date_obj
        if parsed is None:
            raise ValueError(f"Could not parse a complete date from {value!r}.")
        return parsed
