from __future__ import annotations

from typing import TypeVar, overload

from ._internal import _core  # pyright: ignore[reportMissingModuleSource]
from ._types import Array, DType, View, bool_, f32, f64, i64, require_dtype, u64

T = TypeVar("T", bool, int, float)
N = TypeVar("N", int, float)


def _result(data: bytes, dtype: DType[T], /) -> Array[T]:
    view = memoryview(data).cast(dtype.format)
    return Array(view, dtype)


def _operand(values: Array[T], other: Array[T] | T, /) -> View | T:
    if isinstance(other, Array):
        if other.dtype is not values.dtype:
            raise TypeError("Numeric operands must have the same dtype")
        return other.view()
    if type(other) not in (bool, int, float):
        raise TypeError("Numeric operands must be arrays or Python numeric scalars")
    return other


def _like(op: str, values: Array[T], other: Array[T] | T, /) -> Array[T]:
    operand = _operand(values, other)
    buffer = values.view()
    data = _core.binary(op, values.dtype.format, buffer, operand)
    return _result(data, values.dtype)


def _compare(op: str, values: Array[T], other: Array[T] | T, /) -> Array[bool]:
    operand = _operand(values, other)
    buffer = values.view()
    data = _core.binary(op, values.dtype.format, buffer, operand)
    return _result(data, bool_)


def add(values: Array[N], other: Array[N] | N, /) -> Array[N]:
    return _like("add", values, other)


def sub(values: Array[N], other: Array[N] | N, /) -> Array[N]:
    return _like("sub", values, other)


def mul(values: Array[N], other: Array[N] | N, /) -> Array[N]:
    return _like("mul", values, other)


@overload
def div(values: Array[int], other: Array[int] | int, /) -> Array[float]: ...


@overload
def div(values: Array[float], other: Array[float] | float, /) -> Array[float]: ...


def div(
    values: Array[int] | Array[float], other: Array[int] | Array[float] | int | float, /
) -> Array[float]:
    """Divide integers into float64 or preserve a matching floating dtype."""
    if isinstance(other, Array):
        if other.dtype is not values.dtype:
            raise TypeError("Numeric operands must have the same dtype")
        operand = other.view()
    else:
        if type(other) not in (int, float):
            raise TypeError("Numeric division requires a Python int or float scalar")
        operand = other
    dtype = f32 if values.dtype is f32 else f64
    buffer = values.view()
    result = _core.binary("div", values.dtype.format, buffer, operand)
    return _result(result, dtype)


def floordiv(values: Array[int], other: Array[int] | int, /) -> Array[int]:
    """Divide integers, rounding toward negative infinity."""
    return _like("floordiv", values, other)


def mod(values: Array[int], other: Array[int] | int, /) -> Array[int]:
    """Return integer remainders with the sign of the divisor."""
    return _like("mod", values, other)


def pow(values: Array[float], other: Array[float] | float, /) -> Array[float]:
    return _like("pow", values, other)


def neg(values: Array[N], /) -> Array[N]:
    buffer = values.view()
    data = _core.unary("neg", values.dtype.format, buffer)
    return _result(data, values.dtype)


def abs(values: Array[N], /) -> Array[N]:
    buffer = values.view()
    data = _core.unary("abs", values.dtype.format, buffer)
    return _result(data, values.dtype)


def clip(values: Array[N], low: N, high: N, /) -> Array[N]:
    """Clamp numeric values to scalar bounds in one pass."""
    buffer = values.view()
    data = _core.clip(values.dtype.format, buffer, low, high)
    return _result(data, values.dtype)


def eq(values: Array[T], other: Array[T] | T, /) -> Array[bool]:
    return _compare("eq", values, other)


def ne(values: Array[T], other: Array[T] | T, /) -> Array[bool]:
    return _compare("ne", values, other)


def lt(values: Array[N], other: Array[N] | N, /) -> Array[bool]:
    return _compare("lt", values, other)


def le(values: Array[N], other: Array[N] | N, /) -> Array[bool]:
    return _compare("le", values, other)


def gt(values: Array[N], other: Array[N] | N, /) -> Array[bool]:
    return _compare("gt", values, other)


def ge(values: Array[N], other: Array[N] | N, /) -> Array[bool]:
    return _compare("ge", values, other)


def and_(values: Array[bool], other: Array[bool] | bool, /) -> Array[bool]:
    return _like("and", values, other)


def or_(values: Array[bool], other: Array[bool] | bool, /) -> Array[bool]:
    return _like("or", values, other)


def xor(values: Array[bool], other: Array[bool] | bool, /) -> Array[bool]:
    return _like("xor", values, other)


def not_(values: Array[bool], /) -> Array[bool]:
    buffer = values.view()
    data = _core.unary("not", values.dtype.format, buffer)
    return _result(data, bool_)


def _reduce(
    op: str,
    values: Array[int] | Array[float] | Array[bool],
    mask: Array[bool] | None,
    ddof: int = 0,
    /,
) -> int | float:
    buffer = values.view()
    return _core.reduce(
        op, values.dtype.format, buffer, None if mask is None else mask.view(), ddof
    )


@overload
def sum(
    values: Array[int] | Array[bool], /, *, where: Array[bool] | None = None
) -> int: ...


@overload
def sum(values: Array[float], /, *, where: Array[bool] | None = None) -> float: ...


def sum(
    values: Array[int] | Array[float] | Array[bool],
    /,
    *,
    where: Array[bool] | None = None,
) -> int | float:
    """Sum selected values. Use int64 or float64 accumulation."""
    return _reduce("sum", values, where)


@overload
def prod(values: Array[int], /, *, where: Array[bool] | None = None) -> int: ...


@overload
def prod(values: Array[float], /, *, where: Array[bool] | None = None) -> float: ...


def prod(
    values: Array[int] | Array[float], /, *, where: Array[bool] | None = None
) -> int | float:
    """Multiply selected values, returning one for an empty selection."""
    return _reduce("prod", values, where)


@overload
def min(values: Array[int], /, *, where: Array[bool] | None = None) -> int: ...


@overload
def min(values: Array[float], /, *, where: Array[bool] | None = None) -> float: ...


def min(
    values: Array[int] | Array[float], /, *, where: Array[bool] | None = None
) -> int | float:
    return _reduce("min", values, where)


@overload
def max(values: Array[int], /, *, where: Array[bool] | None = None) -> int: ...


@overload
def max(values: Array[float], /, *, where: Array[bool] | None = None) -> float: ...


def max(
    values: Array[int] | Array[float], /, *, where: Array[bool] | None = None
) -> int | float:
    return _reduce("max", values, where)


def mean(
    values: Array[int] | Array[float], /, *, where: Array[bool] | None = None
) -> float:
    reduction = _reduce("mean", values, where)
    return float(reduction)


def var(
    values: Array[int] | Array[float],
    /,
    *,
    where: Array[bool] | None = None,
    ddof: int = 0,
) -> float:
    """Return the variance over the selected values."""
    reduction = _reduce("var", values, where, ddof)
    return float(reduction)


def std(
    values: Array[int] | Array[float],
    /,
    *,
    where: Array[bool] | None = None,
    ddof: int = 0,
) -> float:
    """Return the standard deviation over the selected values."""
    reduction = _reduce("std", values, where, ddof)
    return float(reduction)


def argmin(
    values: Array[int] | Array[float], /, *, where: Array[bool] | None = None
) -> int:
    reduction = _reduce("argmin", values, where)
    return int(reduction)


def argmax(
    values: Array[int] | Array[float], /, *, where: Array[bool] | None = None
) -> int:
    reduction = _reduce("argmax", values, where)
    return int(reduction)


def any(
    values: Array[int] | Array[float] | Array[bool],
    /,
    *,
    where: Array[bool] | None = None,
) -> bool:
    reduction = _reduce("any", values, where)
    return bool(reduction)


def all(
    values: Array[int] | Array[float] | Array[bool],
    /,
    *,
    where: Array[bool] | None = None,
) -> bool:
    reduction = _reduce("all", values, where)
    return bool(reduction)


def nnz(
    values: Array[int] | Array[float] | Array[bool],
    /,
    *,
    where: Array[bool] | None = None,
) -> int:
    """Count selected nonzero values."""
    reduction = _reduce("nnz", values, where)
    return int(reduction)


def _scan(
    values: Array[int] | Array[float], product: bool, /
) -> Array[int] | Array[float]:
    buffer = values.view()
    data = _core.scan(values.dtype.format, buffer, product)
    if values.dtype.format in ("b", "h", "i", "q"):
        return _result(data, i64)
    if values.dtype.format in ("B", "H", "I", "Q"):
        return _result(data, u64)
    return _result(data, f64)


@overload
def cumsum(values: Array[int], /) -> Array[int]: ...


@overload
def cumsum(values: Array[float], /) -> Array[float]: ...


def cumsum(values: Array[int] | Array[float], /) -> Array[int] | Array[float]:
    return _scan(values, False)


@overload
def cumprod(values: Array[int], /) -> Array[int]: ...


@overload
def cumprod(values: Array[float], /) -> Array[float]: ...


def cumprod(values: Array[int] | Array[float], /) -> Array[int] | Array[float]:
    return _scan(values, True)


def dot(left: Array[float], right: Array[float], /) -> float:
    """Return the inner product of two matching floating-point vectors."""
    if left.dtype is not right.dtype:
        raise TypeError("Numeric operands must have the same dtype")
    left_buffer = left.view()
    right_buffer = right.view()
    return _core.dot(left.dtype.format, left_buffer, right_buffer)


def norm(values: Array[float], /) -> float:
    """Return the Euclidean norm of a floating vector."""
    buffer = values.view()
    return _core.norm(values.dtype.format, buffer)


def quantile(
    values: Array[int] | Array[float],
    q: float,
    /,
    *,
    where: Array[bool] | None = None,
) -> float:
    """Return a linear quantile of the selected values without reordering input."""
    buffer = values.view()
    return _core.quantile(
        values.dtype.format, buffer, None if where is None else where.view(), q
    )


def percentile(
    values: Array[int] | Array[float],
    p: float,
    /,
    *,
    where: Array[bool] | None = None,
) -> float:
    """Return a linear percentile of the selected values on a 0 to 100 scale."""
    if not 0 <= p <= 100:
        raise ValueError("p must be between zero and one hundred")
    return quantile(values, p / 100, where=where)


def median(
    values: Array[int] | Array[float], /, *, where: Array[bool] | None = None
) -> float:
    """Return the midpoint quantile of the selected values."""
    return quantile(values, 0.5, where=where)


def astype(
    values: Array[int] | Array[float] | Array[bool], /, *, dtype: DType[T]
) -> Array[T]:
    """Explicitly convert to a supported dtype, rejecting out-of-range values."""
    require_dtype(dtype)
    buffer = values.view()
    data = _core.cast(values.dtype.format, dtype.format, buffer)
    return _result(data, dtype)
