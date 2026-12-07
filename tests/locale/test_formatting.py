from datetime import UTC, date, datetime, time, timedelta
from decimal import Decimal
from typing import assert_type

import pytest

pytest.importorskip("babel")

from babel.core import UnknownLocaleError  # noqa: E402
from babel.numbers import NumberFormatError  # noqa: E402

from papilio_tools.locale.formatting import Locale  # noqa: E402


def test_formats_independent_locales_and_number_systems() -> None:
    german = Locale("de-DE")
    american = Locale("en_US")
    amount = Decimal("1234.50")
    assert german.currency(amount, "EUR") == "1.234,50 €"
    assert american.currency(amount, "USD") == "$1,234.50"
    assert assert_type(german.parse_decimal("1.234,50"), Decimal) == amount
    with pytest.raises(NumberFormatError):
        german.parse_decimal("12.34,50")
    with pytest.raises(NumberFormatError):
        german.parse_decimal("NaN")

    arabic = Locale("ar-EG", numbering_system="default")
    assert arabic.parse_decimal("١٬٢٣٤٫٥٠") == amount
    assert arabic.decimal(amount) == "1٬234٫5"
    assert Locale("hi-IN").decimal(1234567) == "12,34,567"
    assert Locale("ja-JP").list(["A", "B", "C"]) == "A、B、C"
    assert Locale("fr-FR").unit(2, "length-kilometer") == "2 kilomètres"
    assert Locale("zh-Hant-TW").percent(Decimal("0.25")) == "25%"
    with pytest.raises(UnknownLocaleError):
        Locale("zzz-ZZ")


def test_formats_aware_instants_in_an_explicit_timezone() -> None:
    instant = datetime(2024, 3, 19, 21, tzinfo=UTC)
    iran = Locale("fa-IR", timezone="Asia/Tehran")
    england = Locale("en-GB", timezone="UTC")
    assert iran.datetime(instant, style="yyyy-MM-dd HH:mm") == "2024-03-20 00:30"
    assert england.datetime(instant, style="yyyy-MM-dd HH:mm") == "2024-03-19 21:00"
    assert iran.date(date(2024, 3, 20), style="yyyy/MM/dd") == "2024/03/20"
    assert iran.time(time(12, 30), style="HH:mm") == "12:30"
    assert england.relative(timedelta(days=-1)) == "1 day ago"
    with pytest.raises(ValueError, match="timezone-aware"):
        iran.datetime(instant.replace(tzinfo=None))


def test_date_and_datetime_ranges_use_local_patterns() -> None:
    french = Locale("fr-FR", timezone="Europe/Paris")
    assert french.date_range(date(2024, 3, 20), date(2024, 3, 21)) == "20–21 mars 2024"
    start = datetime(2024, 3, 20, 21, tzinfo=UTC)
    end = datetime(2024, 3, 20, 23, tzinfo=UTC)
    rendered = french.datetime_range(start, end)
    assert "22:00" in rendered
    assert "00:00" in rendered
    with pytest.raises(ValueError, match="end instant"):
        french.datetime_range(end, start)
