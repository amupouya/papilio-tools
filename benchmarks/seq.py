"""Measure Seq against the equivalent native Python iterator pipelines."""

from itertools import pairwise
from statistics import median
from timeit import Timer

from papilio_tools import seq


def keep(value: int) -> bool:
    return value % 5 != 0


def double(value: int) -> int:
    return value * 2


def main() -> None:
    for size in (100_000, 1_000_000):
        items = range(size)
        cases = {
            "map + filter": (
                lambda: seq.iter(items).filter(keep).map(double).to_list(),
                lambda: list(map(double, filter(keep, items))),
            ),
            "pairwise": (
                lambda: seq.iter(items).windowed(2).to_list(),
                lambda: list(pairwise(items)),
            ),
        }
        for name, (wrapped, native) in cases.items():
            assert wrapped() == native()
            timers = (Timer(wrapped), Timer(native))
            samples: tuple[list[float], list[float]] = ([], [])
            for trial in range(7):
                for turn in range(2):
                    index = (trial + turn) % 2
                    samples[index].append(timers[index].timeit(number=3) * 1000 / 3)
            seq_ms, native_ms = map(median, samples)
            print(f"{name}, n={size:,}: Seq {seq_ms:.3f} ms, native {native_ms:.3f} ms")


if __name__ == "__main__":
    main()
