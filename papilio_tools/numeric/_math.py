from __future__ import annotations

from ._internal import _core  # pyright: ignore[reportMissingModuleSource]
from ._types import Array, bool_


def _real(op: str, values: Array[float], /) -> Array[float]:
    dtype = values.dtype
    result = _core.unary(op, dtype.format, values.view())
    return Array(memoryview(result).cast(dtype.format), dtype)


def _classify(op: str, values: Array[float], /) -> Array[bool]:
    result = _core.unary(op, values.dtype.format, values.view())
    return Array(memoryview(result).cast("?"), bool_)


def sqrt(values: Array[float], /) -> Array[float]:
    return _real("sqrt", values)


def exp(values: Array[float], /) -> Array[float]:
    return _real("exp", values)


def log(values: Array[float], /) -> Array[float]:
    return _real("log", values)


def log1p(values: Array[float], /) -> Array[float]:
    return _real("log1p", values)


def log2(values: Array[float], /) -> Array[float]:
    return _real("log2", values)


def log10(values: Array[float], /) -> Array[float]:
    return _real("log10", values)


def sin(values: Array[float], /) -> Array[float]:
    return _real("sin", values)


def cos(values: Array[float], /) -> Array[float]:
    return _real("cos", values)


def tan(values: Array[float], /) -> Array[float]:
    return _real("tan", values)


def floor(values: Array[float], /) -> Array[float]:
    return _real("floor", values)


def ceil(values: Array[float], /) -> Array[float]:
    return _real("ceil", values)


def trunc(values: Array[float], /) -> Array[float]:
    return _real("trunc", values)


def isnan(values: Array[float], /) -> Array[bool]:
    return _classify("isnan", values)


def isinf(values: Array[float], /) -> Array[bool]:
    return _classify("isinf", values)


def isfinite(values: Array[float], /) -> Array[bool]:
    return _classify("isfinite", values)
