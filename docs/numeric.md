# Numeric

Numeric works on typed one-dimensional buffers. It uses C for numeric kernels
and OpenBLAS directly for compatible floating-point dot products. Neither
NumPy nor pandas is an execution dependency.

## Install

Install Numeric from a compatible binary wheel:

```sh
python -m pip install --only-binary=:all: 'papilio-tools[numeric]'
```

The extra selects the companion native wheel. It includes OpenBLAS and
does not compile C on your machine, use a system
OpenBLAS package, or install NumPy or SciPy. A plain Tools install has no
native dependency.

The release matrix builds for Linux (including Alpine), macOS, and Windows
on x86-64 and ARM64. These wheels require regular CPython 3.11 or newer. Check the
[release files](https://pypi.org/project/papilio-tools-numeric/#files) for
what is available to install now.

To build and test the Linux x86-64 wheelhouse from the checkout on a machine
with Docker, use the same path as CI:

```sh
python -m pip install build 'cibuildwheel>=4.3,<5'
python -m build --wheel --outdir wheelhouse
python -m cibuildwheel src/papilio_tools/numeric/_internal --output-dir wheelhouse
python -m pip install --no-index --find-links=wheelhouse 'papilio-tools[numeric]'
```

## Work with typed data

Save this example as `revenue.py` and run `python revenue.py`.

```python
from papilio_tools import numeric

prices = numeric.array([150, 200, 125], dtype=numeric.i32)
quantities = numeric.array([2, 1, 4], dtype=numeric.i32)
totals = numeric.mul(prices, quantities)
selected = numeric.gt(totals, 250)
print(numeric.sum(totals, where=selected))

x = numeric.array([1.0, 2.0, 3.0], dtype=numeric.f64)
y = numeric.array([4.0, 5.0, 6.0], dtype=numeric.f64)
print(numeric.dot(x, y))
```

```text
800
32.0
```

## Operations and dtypes

The storage types are signed `i8`, `i16`, `i32`, `i64`, unsigned `u8`,
`u16`, `u32`, `u64`, floats `f32` and `f64`, and boolean `bool_`.
Binary operations use arrays with matching dtypes and lengths, or a scalar.
Integer arrays take Python ints, float arrays take Python ints or floats,
and boolean arrays take bools. A scalar is broadcast in the C loop without
allocating a filled array. Use `astype(values, dtype=numeric.f64)` for a deliberate dtype
conversion. Float-to-integer casts truncate toward zero and reject
non-finite or out-of-range values. Float destinations may round the value.

| Family | Operations |
| --- | --- |
| Arithmetic | `add`, `sub`, `mul`, `div`, `floordiv`, `mod`, `neg`, `abs`, `clip`, `pow` |
| Comparisons and masks | `eq`, `ne`, `lt`, `le`, `gt`, `ge`, `and_`, `or_`, `xor`, `not_` |
| Reductions | `sum`, `prod`, `min`, `max`, `argmin`, `argmax`, `mean`, `median`, `quantile`, `percentile`, `var`, `std`, `any`, `all`, `nnz` |
| Prefix operations | `cumsum`, `cumprod` |
| Float math | `sqrt`, `exp`, `log`, `log1p`, `log2`, `log10`, `sin`, `cos`, `tan`, `floor`, `ceil`, `trunc`, `isnan`, `isinf`, `isfinite` |
| Linear algebra | `dot` and Euclidean `norm` on `f32` or `f64` |

- Elementwise results keep their input dtype except comparisons and
  classification, which return a boolean array, and integer `div`, which
  returns `f64`. Integer arithmetic wraps at its result width. Integer
  `floordiv` and `mod` follow Python's sign rules. Integer division by zero
  raises `ZeroDivisionError`; floating operations follow IEEE behavior.
- `pow` and float math require floating arrays. Boolean operations take
  boolean arrays or boolean scalars. A boolean reduction with `sum` counts
  true values. `nnz` counts nonzero values without a temporary mask.
- Numeric reductions accept a same-length boolean `where` mask. False
  entries do not participate. Empty selections return zero for `sum`,
  one for `prod`, NaN for `mean`, `var`, and `std`, and raise for
  extrema and their indices. `argmin` and `argmax` return the first matching
  index in the original array. `var` and `std` accept nonnegative `ddof`.
- Integer `sum` and `prod` accumulate at 64 bits, retaining signedness,
  and return Python integers. Prefix operations return `i64` for signed
  input, `u64` for unsigned input, and `f64` for float input. `clip` uses scalar bounds and rejects a lower bound greater
  than the upper bound.

`quantile` accepts a probability in `[0, 1]`. `percentile` uses the same
linear interpolation on a `[0, 100]` scale. Both accept a `where` mask and
return a Python float without reordering the input. An empty selection
raises `ValueError`; a selected NaN propagates.

For example, the following works without NumPy:

```python
from papilio_tools import numeric

values = numeric.array([-2.0, 3.0, 5.0], dtype=numeric.f32)
positive = numeric.gt(values, 0)
assert numeric.mean(values, where=positive) == 4.0
assert numeric.percentile(values, 75, where=positive) == 4.5
assert numeric.cumsum(numeric.clip(values, 0, 4)).tolist() == [0.0, 3.0, 7.0]
```

Use `from_buffer(memoryview(source), dtype=numeric.i32)` to borrow a compatible
buffer without copying. It checks the native format and retains its exporter
until the Numeric array is no longer used. `values.view()` returns an independent,
read-only view. Numeric does not mutate the source. When borrowing memory, do not
modify its contents concurrently with a computation.

Compatible contiguous float32 and float64 arrays use CBLAS. Strided or
unaligned views use a C loop without copying or importing another array
library. The order of floating-point additions may differ between these paths.
