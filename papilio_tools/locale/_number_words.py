from decimal import Decimal
from importlib import import_module
from typing import Protocol, cast


class _NumberWords(Protocol):
    def num2words(
        self, value: int | Decimal, /, *, lang: str, to: str, **options: str
    ) -> str: ...


words = cast(_NumberWords, import_module("num2words")).num2words
