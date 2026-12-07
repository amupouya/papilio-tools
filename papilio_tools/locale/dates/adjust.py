from datetime import date, datetime
from importlib import import_module
from typing import Protocol, TypeVar, cast

D = TypeVar("D", date, datetime)


class _Delta(Protocol):
    def __radd__(self, value: D, /) -> D: ...


class _Native(Protocol):
    def relativedelta(self, *, months: int) -> _Delta: ...


_native = cast(_Native, import_module("dateutil.relativedelta"))


def add_months(value: D, months: int, /) -> D:
    """Shift by Gregorian months, clamping days past the target month end."""
    delta = _native.relativedelta(months=months)
    return value + delta
