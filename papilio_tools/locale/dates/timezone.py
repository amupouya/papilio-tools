from datetime import datetime, tzinfo
from importlib import import_module
from typing import Literal, Protocol, cast
from zoneinfo import ZoneInfo

Fold = Literal[0, 1]


class _TimezoneChecks(Protocol):
    def datetime_exists(self, value: datetime, /) -> bool: ...
    def datetime_ambiguous(self, value: datetime, /) -> bool: ...


_checks = cast(_TimezoneChecks, import_module("dateutil.tz"))


def localize(
    value: datetime, timezone: str | tzinfo, /, *, fold: Fold | None = None
) -> datetime:
    """Attach an IANA zone to a wall time and validate daylight-saving transitions."""
    if value.utcoffset() is not None:
        raise ValueError("Localizing a wall time requires a naive datetime.")
    zone = ZoneInfo(timezone) if isinstance(timezone, str) else timezone
    result = value.replace(tzinfo=zone, fold=0 if fold is None else fold)
    if not _checks.datetime_exists(result):
        raise ValueError(f"{value.isoformat()} does not exist in {zone}.")
    if fold is None and _checks.datetime_ambiguous(result):
        raise ValueError(
            f"{value.isoformat()} is ambiguous in {zone}. Pass fold=0 or 1."
        )
    return result
