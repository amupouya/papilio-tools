from array import array
from typing import assert_type

import pytest

try:
    from papilio_tools import numeric
except ModuleNotFoundError as error:
    if error.name != "_papilio_tools_native":
        raise
    pytest.skip("Numeric requires the native wheel", allow_module_level=True)


def test_typed_numeric_slice() -> None:
    prices = numeric.array([150, 200, 125], dtype=numeric.i32)
    quantities = numeric.array([2, 1, 4], dtype=numeric.i32)
    totals = numeric.mul(prices, quantities)
    selected = numeric.gt(totals, 250)
    revenue = numeric.sum(totals, where=selected)
    assert_type(totals, numeric.Array[int])
    assert_type(selected, numeric.Array[bool])
    assert_type(revenue, int)
    assert totals.dtype is numeric.i32
    assert selected.dtype is numeric.bool_
    assert totals.tolist() == [300, 200, 500]
    assert selected.tolist() == [True, False, True]
    assert revenue == 800


def test_int32_overflow_does_not_change_storage_or_accumulator_width() -> None:
    values = numeric.array([-(2**31), 2**31 - 1], dtype=numeric.i32)
    doubled = numeric.mul(values, 2)
    assert doubled.tolist() == [0, -2]
    maximum = numeric.array([2**31 - 1, 2**31 - 1], dtype=numeric.i32)
    assert numeric.sum(maximum) == 2**32 - 2
    with pytest.raises(OverflowError, match="int32"):
        numeric.gt(values, 2**31)


def test_mask_is_not_a_filtered_copy_and_accepts_reversed_views() -> None:
    values = numeric.array([2, -3, 5, 6], dtype=numeric.i32)
    backing = numeric.array([True, False, True, False], dtype=numeric.bool_)
    mask = numeric.from_buffer(backing.view()[::-1], dtype=numeric.bool_)
    assert numeric.sum(values, where=mask) == 3
    assert numeric.sum(numeric.array([], dtype=numeric.i32)) == 0
    with pytest.raises(ValueError, match="same length"):
        numeric.sum(values, where=numeric.array([False], dtype=numeric.bool_))


def test_external_view_pins_the_exporter_and_keeps_its_stride() -> None:
    original = array("i", [10, 0, 20, 0, 30])
    view = memoryview(original)[::2]
    values = numeric.from_buffer(view, dtype=numeric.i32)
    view.release()
    original[2] = 50
    result = values.view()
    assert result.readonly and result.strides == (8,)
    result.release()
    assert numeric.mul(values, 2).tolist() == [20, 100, 60]
    with pytest.raises(TypeError, match="native float64"):
        numeric.from_buffer(memoryview(original), dtype=numeric.f64)


def test_blas_dot_and_strided_fallback() -> None:
    x = numeric.array([1.0, 2.0, 3.0], dtype=numeric.f64)
    y = numeric.array([4.0, 5.0, 6.0], dtype=numeric.f64)
    reverse = numeric.from_buffer(x.view()[::-1], dtype=numeric.f64)
    result = numeric.dot(x, y)
    assert_type(result, float)
    assert result == 32.0
    assert numeric.dot(reverse, y) == 28.0
    empty = numeric.array([], dtype=numeric.f64)
    assert numeric.dot(empty, empty) == 0.0
    with pytest.raises(ValueError, match="same length"):
        numeric.dot(empty, y)


def test_integer_arithmetic_has_defined_wraparound_and_floor_division() -> None:
    low = -(2**63)
    values = numeric.array([-7, 7, low, 2**63 - 1], dtype=numeric.i64)
    assert numeric.add(values, 1).tolist() == [-6, 8, low + 1, low]
    assert numeric.sub(values, 1).tolist() == [-8, 6, 2**63 - 1, 2**63 - 2]
    assert numeric.abs(values).tolist() == [7, 7, low, 2**63 - 1]
    assert numeric.neg(values).tolist() == [7, -7, low, low + 1]
    divisor = numeric.array([3, -3, -1, 3], dtype=numeric.i64)
    assert numeric.floordiv(values, divisor).tolist() == [-3, -3, low, (2**63 - 1) // 3]
    assert numeric.mod(values, divisor).tolist() == [2, -2, 0, (2**63 - 1) % 3]
    assert numeric.div(numeric.array([3], dtype=numeric.i32), 2).tolist() == [1.5]
    with pytest.raises(ZeroDivisionError):
        numeric.floordiv(values, 0)
    with pytest.raises(ZeroDivisionError):
        numeric.div(values, 0)


def test_comparisons_and_mask_operations_preserve_logical_positions() -> None:
    values = numeric.array([4, -2, 4, 0], dtype=numeric.i32)
    assert numeric.eq(values, 4).tolist() == [True, False, True, False]
    assert numeric.ne(values, 4).tolist() == [False, True, False, True]
    assert numeric.lt(values, 0).tolist() == [False, True, False, False]
    assert numeric.le(values, 0).tolist() == [False, True, False, True]
    high = numeric.ge(values, 4)
    nonnegative = numeric.ge(values, 0)
    assert numeric.and_(high, nonnegative).tolist() == [True, False, True, False]
    assert numeric.or_(high, numeric.not_(nonnegative)).tolist() == [
        True,
        True,
        True,
        False,
    ]
    assert numeric.xor(high, nonnegative).tolist() == [False, False, False, True]
    assert numeric.any(values) and not numeric.all(values)
    assert numeric.nnz(values) == 3
    assert numeric.sum(high) == 2


def test_reductions_and_scans_widen_without_losing_integer_order() -> None:
    values = numeric.array([5, 2, 5, 3], dtype=numeric.i32)
    mask = numeric.array([False, True, True, True], dtype=numeric.bool_)
    assert numeric.prod(values, where=mask) == 30
    assert numeric.min(values, where=mask) == 2
    assert numeric.max(values) == 5
    assert numeric.argmin(values) == 1
    assert numeric.argmax(values) == 0
    assert numeric.argmax(values, where=mask) == 2
    assert numeric.mean(values, where=mask) == pytest.approx(10 / 3)
    assert numeric.var(values) == pytest.approx(1.6875)
    assert numeric.std(values, ddof=1) == pytest.approx(1.5)
    prefix = numeric.cumsum(values)
    assert_type(prefix, numeric.Array[int])
    assert prefix.dtype is numeric.i64
    assert prefix.tolist() == [5, 7, 12, 15]
    assert numeric.cumprod(values).tolist() == [5, 10, 50, 150]
    empty = numeric.array([], dtype=numeric.i32)
    assert numeric.prod(empty) == 1 and numeric.all(empty) and not numeric.any(empty)
    assert numeric.cumsum(empty).tolist() == []
    with pytest.raises(ValueError, match="selected value"):
        numeric.min(empty)
    with pytest.raises(ValueError, match="nonnegative ddof"):
        numeric.var(values, ddof=-1)


def test_float32_and_float64_do_not_promote_implicitly() -> None:
    values = numeric.array([1.5, 2.0], dtype=numeric.f32)
    result = numeric.div(values, 2.0)
    assert_type(result, numeric.Array[float])
    assert result.dtype is numeric.f32
    assert result.tolist() == [0.75, 1.0]
    assert numeric.dot(values, values) == 6.25
    assert numeric.cumsum(values).dtype is numeric.f64
    mixed = numeric.array([1.0, 3.0], dtype=numeric.f64)
    with pytest.raises(TypeError, match="same dtype"):
        numeric.add(values, mixed)
    wide = numeric.astype(values, dtype=numeric.f64)
    assert numeric.add(wide, mixed).tolist() == [2.5, 5.0]
    assert numeric.astype(values, dtype=numeric.i64).tolist() == [1, 2]
    with pytest.raises(OverflowError, match="target Numeric dtype"):
        numeric.astype(numeric.array([2**31], dtype=numeric.i64), dtype=numeric.i32)
    with pytest.raises(OverflowError, match="target Numeric dtype"):
        numeric.astype(
            numeric.array([float("inf")], dtype=numeric.f64), dtype=numeric.i64
        )


def test_float_special_values_follow_the_numeric_contract() -> None:
    from math import copysign, isinf, isnan

    values = numeric.array([float("nan"), -0.0, 3.0, float("inf")], dtype=numeric.f64)
    assert numeric.isnan(values).tolist() == [True, False, False, False]
    assert numeric.isinf(values).tolist() == [False, False, False, True]
    assert numeric.sum(values, where=numeric.isfinite(values)) == 3.0
    assert isnan(numeric.min(values))
    assert numeric.argmax(values) == 0
    assert copysign(1, numeric.min(numeric.array([0.0, -0.0], dtype=numeric.f64))) == -1
    assert copysign(1, numeric.max(numeric.array([-0.0, 0.0], dtype=numeric.f64))) == 1
    assert numeric.clip(
        numeric.array([-1, 5, 50], dtype=numeric.i32), 0, 10
    ).tolist() == [0, 5, 10]
    assert isnan(numeric.clip(values, 0.0, 2.0).tolist()[0])
    with pytest.raises(ValueError, match="lower bound"):
        numeric.clip(values, 2.0, 0.0)
    huge = numeric.array([-1e308, 1e308], dtype=numeric.f64)
    assert isinf(numeric.var(huge))
    assert numeric.std(huge) == pytest.approx(1e308)
    tiny = numeric.array([-1e-200, 1e-200], dtype=numeric.f64)
    assert numeric.var(tiny) == 0.0
    assert numeric.std(tiny) == pytest.approx(1e-200, abs=0)


def test_common_float_kernels_at_both_widths() -> None:
    from math import pi

    for dtype in (numeric.f32, numeric.f64):
        positive = numeric.array([1.0, 4.0, 9.0], dtype=dtype)
        assert numeric.sqrt(positive).tolist() == [1.0, 2.0, 3.0]
        assert numeric.pow(positive, 2).tolist() == [1.0, 16.0, 81.0]
        assert numeric.exp(numeric.log(positive)).tolist() == pytest.approx(
            [1.0, 4.0, 9.0]
        )
        assert numeric.log1p(numeric.array([0.0], dtype=dtype)).tolist() == [0.0]
        assert numeric.log2(numeric.array([8.0], dtype=dtype)).tolist() == [3.0]
        assert numeric.log10(numeric.array([100.0], dtype=dtype)).tolist() == [2.0]
        angles = numeric.array([0.0, pi / 4], dtype=dtype)
        assert numeric.sin(angles).tolist() == pytest.approx([0.0, 2**-0.5])
        assert numeric.cos(angles).tolist() == pytest.approx([1.0, 2**-0.5])
        assert numeric.tan(angles).tolist() == pytest.approx([0.0, 1.0])
        fractional = numeric.array([-1.9, 1.9], dtype=dtype)
        assert numeric.floor(fractional).tolist() == [-2.0, 1.0]
        assert numeric.ceil(fractional).tolist() == [-1.0, 2.0]
        assert numeric.trunc(fractional).tolist() == [-1.0, 1.0]


@pytest.mark.parametrize(
    ("dtype", "low", "high"),
    (
        (numeric.i8, -(2**7), 2**7 - 1),
        (numeric.i16, -(2**15), 2**15 - 1),
        (numeric.i32, -(2**31), 2**31 - 1),
        (numeric.i64, -(2**63), 2**63 - 1),
        (numeric.u8, 0, 2**8 - 1),
        (numeric.u16, 0, 2**16 - 1),
        (numeric.u32, 0, 2**32 - 1),
        (numeric.u64, 0, 2**64 - 1),
    ),
)
def test_fixed_width_integer_families(
    dtype: numeric.DType[int], low: int, high: int
) -> None:
    values = numeric.array([high, low, 1], dtype=dtype)
    assert numeric.add(values, 1).tolist()[0] == low
    assert numeric.min(values) == low
    assert numeric.max(values) == high
    assert numeric.argmax(values) == 0
    assert numeric.floordiv(values, 2).tolist() == [high // 2, low // 2, 0]
    assert numeric.mod(values, 2).tolist() == [high % 2, low % 2, 1]
    result = numeric.cumsum(values)
    assert result.dtype is (numeric.u64 if low == 0 else numeric.i64)
    assert result.tolist()[0] == high
    with pytest.raises(OverflowError):
        numeric.add(values, high + 1)


def test_uint64_never_becomes_a_signed_accumulator_or_extreme() -> None:
    values = numeric.array([2**64 - 1, 1], dtype=numeric.u64)
    assert numeric.sum(values) == 0
    assert numeric.prod(values) == 2**64 - 1
    assert numeric.cumsum(values).tolist() == [2**64 - 1, 0]
    assert numeric.neg(values).tolist() == [1, 2**64 - 1]
    assert numeric.clip(values, 0, 2**63).tolist() == [2**63, 1]
    with pytest.raises(OverflowError):
        numeric.astype(values, dtype=numeric.i64)
    with pytest.raises(OverflowError):
        numeric.astype(numeric.array([-1], dtype=numeric.i8), dtype=numeric.u8)


def test_quantile_handles_duplicates_masks_and_strides_without_mutating_input() -> None:
    source = numeric.array([100, 4, 4, 3, 10, 4], dtype=numeric.u64)
    values = numeric.from_buffer(source.view()[::-1], dtype=numeric.u64)
    selected = numeric.lt(values, 100)
    assert numeric.median(values, where=selected) == 4.0
    assert numeric.quantile(values, 0.9) == pytest.approx(55.0)
    assert source.tolist() == [100, 4, 4, 3, 10, 4]
    descending = numeric.array(range(128, 0, -1), dtype=numeric.i16)
    assert numeric.median(descending) == 64.5
    with pytest.raises(ValueError, match="between zero and one"):
        numeric.quantile(values, float("nan"))
    with pytest.raises(ValueError, match="selected value"):
        numeric.median(values, where=numeric.gt(values, 100))


def test_percentile_uses_percent_scale_and_keeps_quantile_mask_semantics() -> None:
    values = numeric.array([50, 20, 10, 30, 40], dtype=numeric.i32)
    assert numeric.percentile(values, 0) == 10.0
    assert numeric.percentile(values, 100) == 50.0
    assert numeric.percentile(values, 95) == 48.0
    assert numeric.percentile(values, 50, where=numeric.gt(values, 30)) == 45.0
    with pytest.raises(ValueError, match="between zero and one hundred"):
        numeric.percentile(values, 100.01)


@pytest.mark.parametrize("dtype", [numeric.f32, numeric.f64])
def test_norm_uses_a_stable_strided_fallback(dtype: numeric.DType[float]) -> None:
    values = numeric.array([3.0, 4.0], dtype=dtype)
    assert numeric.norm(values) == pytest.approx(5.0)
    backwards = numeric.from_buffer(values.view()[::-1], dtype=dtype)
    assert numeric.norm(backwards) == pytest.approx(5.0)
    largest = 1e30 if dtype is numeric.f32 else 1e300
    source = numeric.array([largest, 0.0, largest], dtype=dtype)
    strided = numeric.from_buffer(source.view()[::2], dtype=dtype)
    assert numeric.norm(strided) == pytest.approx(largest * 2**0.5)
