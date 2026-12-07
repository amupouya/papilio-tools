from importlib import import_module
from typing import Protocol, cast


class _NumberWords(Protocol):
    def num2words(self, value: int, /, *, lang: str) -> str: ...


_words = cast(_NumberWords, import_module("indic_numtowords"))


def number_to_words(value: int, /) -> str:
    if value < 0:
        raise ValueError("Expected a non-negative integer.")
    return _words.num2words(value, lang="hi")
