"""Explicit transformations for Arabic text."""

from importlib import import_module
from typing import Protocol, cast


class _ArabicText(Protocol):
    def strip_tashkeel(self, text: str, /) -> str: ...
    def normalize_ligature(self, text: str, /) -> str: ...
    def normalize_hamza(self, text: str, /) -> str: ...


_text = cast(_ArabicText, import_module("pyarabic.araby"))


def strip_tashkeel(value: str, /) -> str:
    return _text.strip_tashkeel(value)


def normalize_ligatures(value: str, /) -> str:
    return _text.normalize_ligature(value)


def normalize_hamza(value: str, /) -> str:
    return _text.normalize_hamza(value)
