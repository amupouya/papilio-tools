from unicodedata import decimal


def ascii_digits(value: str, /) -> str:
    """Convert Unicode decimal digits to ASCII and preserve surrounding text."""
    if value.isascii():
        return value
    return "".join(str(decimal(char, char)) for char in value)
