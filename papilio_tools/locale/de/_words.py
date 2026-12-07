from decimal import Decimal

from .._number_words import words


def number_to_words(value: int, /) -> str:
    return words(value, lang="de", to="cardinal")


def ordinal(value: int, /) -> str:
    return words(value, lang="de", to="ordinal")


def amount_to_words(value: Decimal, currency: str, /) -> str:
    return words(value, lang="de", to="currency", currency=currency)
