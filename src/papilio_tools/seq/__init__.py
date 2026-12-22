"""Lazy operations on ordinary Python iterables."""

from heapq import merge as merge_sorted

from ._items import chunk, unique, windowed
from ._seq import Seq, iter

__all__ = ["Seq", "chunk", "iter", "merge_sorted", "unique", "windowed"]
