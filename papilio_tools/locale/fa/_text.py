from persiantools.characters import ar_to_fa
from persiantools.digits import to_word


def normalize_letters(value: str, /) -> str:
    """Normalize Arabic letter variants in Persian text."""
    return ar_to_fa(value)


def number_to_words(value: int, /) -> str:
    return to_word(value)
