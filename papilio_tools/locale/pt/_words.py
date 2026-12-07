from decimal import Decimal
from typing import Literal

from .._number_words import words

Region = Literal["PT", "BR"]
_LANGUAGES = {"PT": "pt", "BR": "pt_BR"}


def number_to_words(value: int, /, *, region: Region = "PT") -> str:
    return words(value, lang=_LANGUAGES[region], to="cardinal")


def ordinal(value: int, /, *, region: Region = "PT") -> str:
    return words(value, lang=_LANGUAGES[region], to="ordinal")


def amount_to_words(value: Decimal, /, *, region: Region = "PT") -> str:
    """Write an amount in euros for Portugal or reais for Brazil."""
    return words(value, lang=_LANGUAGES[region], to="currency")
