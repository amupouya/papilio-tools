# Benchmarks

## Numeric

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

## Seq

Seq uses the base wheel and the standard library only. Run its comparisons
without installing NumPy or the Numeric extra.

```sh
python benchmarks/seq.py
```

The two sides use identical callbacks and input. Both materialize the result,
and timing includes constructing the iterator pipeline. The script checks
equality, rotates the order, and reports seven-sample medians. A sample run
on Linux x86-64, CPython 3.13.7, pinned to one logical CPU:

| Operation | Items | Seq | Native Python |
| --- | ---: | ---: | ---: |
| Filter and map | 100,000 | 18.83 ms | 18.42 ms |
| Pairwise | 100,000 | 11.35 ms | 10.55 ms |
| Filter and map | 1,000,000 | 150.61 ms | 154.83 ms |
| Pairwise | 1,000,000 | 123.60 ms | 119.16 ms |

Seq delegates these operations to the same built-in iterator kernels, so
the results do not establish a general speed advantage. This benchmark
doesn't measure I/O, arbitrary window sizes, or callbacks that do real work.
