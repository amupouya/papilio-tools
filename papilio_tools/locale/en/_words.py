from typing import cast

from inflect import engine

_words = engine()


def plural(noun: str, /, *, count: int = 2) -> str:
    """Choose the English noun form for a count."""
    return _words.plural_noun(noun, count)


def ordinal(value: int, /) -> str:
    return _words.ordinal(str(value))


def number_to_words(value: int, /) -> str:
    return cast(str, _words.number_to_words(str(value), wantlist=False))
