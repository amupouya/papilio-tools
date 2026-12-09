"""Measure masked sums and percentiles on ready buffers."""

from collections.abc import Callable
from math import isclose
from statistics import median
from timeit import timeit

import numpy as np

from papilio_tools import numeric


def timings(
    papilio: Callable[[], int | float], numpy: Callable[[], int | float]
) -> tuple[float, float]:
    papilio_samples: list[float] = []
    numpy_samples: list[float] = []
    cases = ((papilio, papilio_samples), (numpy, numpy_samples))
    for trial in range(7):
        for offset in range(2):
            run, samples = cases[(trial + offset) % 2]
            samples.append(timeit(run, number=10) * 100)
    return median(papilio_samples), median(numpy_samples)


def masked_sum(count: int, rng: np.random.Generator) -> None:
    data = rng.integers(-1000, 1000, count, dtype=np.int32)
    values = numeric.from_buffer(memoryview(data), dtype=numeric.i32)
    for density in (0.01, 0.5, 0.99):
        mask = rng.random(count) < density
        selected = numeric.from_buffer(memoryview(mask), dtype=numeric.bool_)

        def papilio() -> int:
            return numeric.sum(values, where=selected)

        def numpy() -> int:
            return int(np.sum(data, where=mask, dtype=np.int64))

        assert papilio() == numpy()
        left, right = timings(papilio, numpy)
        print(
            f"masked sum n={count:>9,} density={density:.0%}: "
            f"{left:.4f} / {right:.4f} ms"
        )


def p95(count: int, rng: np.random.Generator) -> None:
    data = rng.random(count)
    values = numeric.from_buffer(memoryview(data), dtype=numeric.f64)

    def papilio() -> float:
        return numeric.percentile(values, 95)

    def numpy() -> float:
        return float(np.percentile(data, 95))

    assert isclose(papilio(), numpy(), rel_tol=1e-12)
    left, right = timings(papilio, numpy)
    print(f"p95        n={count:>9,}: {left:.4f} / {right:.4f} ms")


if __name__ == "__main__":
    print("Papilio / NumPy, lower is better")
    masked_rng = np.random.default_rng(42)
    percentile_rng = np.random.default_rng(42)
    for size in (100_000, 1_000_000):
        masked_sum(size, masked_rng)
        p95(size, percentile_rng)
