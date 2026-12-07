from collections.abc import Callable
from typing import Literal, Protocol, cast

from opencc import OpenCC

Preset = Literal["s2t", "t2s", "s2tw", "s2twp", "s2hk", "tw2sp", "tw2s", "hk2s"]


class _Converter(Protocol):
    def convert(self, value: str, /) -> str: ...


_opencc = cast(Callable[[str], _Converter], OpenCC)


class Converter:
    """Reuse one OpenCC dictionary configuration across conversions."""

    def __init__(self, preset: Preset, /) -> None:
        self._converter = _opencc(f"{preset}.json")

    def convert(self, value: str, /) -> str:
        return self._converter.convert(value)
