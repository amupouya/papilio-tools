from .._number_words import words


def number_to_words(value: int, /) -> str:
    return words(value, lang="tr", to="cardinal")


def ordinal(value: int, /) -> str:
    return words(value, lang="tr", to="ordinal")
