from datetime import date, datetime, time

from ..text import ascii_digits


def parse_date(value: str, /) -> date:
    """Parse an ISO date."""
    normalized = ascii_digits(value.strip())
    return date.fromisoformat(normalized)


def parse_time(value: str, /) -> time:
    """Parse an ISO time, with an optional UTC offset."""
    normalized = ascii_digits(value.strip())
    return time.fromisoformat(normalized)


def parse_datetime(value: str, /) -> datetime:
    """Parse an ISO timestamp with an explicit UTC offset."""
    normalized = ascii_digits(value.strip())
    result = datetime.fromisoformat(normalized)
    if result.utcoffset() is None:
        raise ValueError("An ISO timestamp must include a UTC offset.")
    return result
