# Numeric benchmark

Run this with the [native wheel](../docs/numeric.md) installed in an isolated
environment. NumPy is only a comparison and data generator in this script.

```sh
python -m pip install numpy
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python benchmarks/numeric.py
```

The benchmark uses seeded random int32 values and boolean masks for masked
sums, and uniform float64 values for the 95th percentile. It checks matching
results and reports the median of seven rotated samples with ten calls per
sample. Timings include the public API, buffer acquisition, any scratch
allocation, and result creation. Input generation is outside the timings.

Sample run on Linux x86-64, CPython 3.13.7, NumPy 2.5.5, pinned to one logical
CPU:

| Operation | Rows | Mask density | Numeric | NumPy |
| --- | ---: | ---: | ---: | ---: |
| Masked sum | 100,000 | 1% | 0.048 ms | 0.092 ms |
| Masked sum | 100,000 | 50% | 0.048 ms | 0.889 ms |
| Masked sum | 100,000 | 99% | 0.046 ms | 0.138 ms |
| Masked sum | 1,000,000 | 1% | 0.514 ms | 0.910 ms |
| Masked sum | 1,000,000 | 50% | 0.487 ms | 8.790 ms |
| Masked sum | 1,000,000 | 99% | 0.413 ms | 1.116 ms |
| p95 | 100,000 | — | 0.563 ms | 0.775 ms |
| p95 | 1,000,000 | — | 5.450 ms | 6.977 ms |

These measurements are workload-specific. In another run using a different
sequence of random values, p95 at one million elements took 12.19 ms in
Numeric and 12.00 ms in NumPy. Neither run measures Python object conversion,
strided workloads, or other operations.
