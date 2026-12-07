from decimal import Decimal

from .._number_words import words


def number_to_words(value: int, /) -> str:
    return words(value, lang="es", to="cardinal")


def ordinal(value: int, /) -> str:
    return words(value, lang="es", to="ordinal")


def amount_to_words(value: Decimal, currency: str, /) -> str:
    return words(value, lang="es", to="currency", currency=currency)
