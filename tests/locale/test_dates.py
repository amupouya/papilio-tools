from datetime import UTC, date, datetime, time, timedelta
from typing import assert_type
from zoneinfo import ZoneInfo

import pytest

from papilio_tools.locale import dates


def test_iso_dates_times_and_timestamps() -> None:
    assert dates.parse_date("۲۰۲۴-۰۲-۲۹") == date(2024, 2, 29)
    assert dates.parse_time("۱۲:۳۴:۵۶") == time(12, 34, 56)
    instant = assert_type(dates.parse_datetime("2024-03-19T21:00:00Z"), datetime)
    assert instant == datetime(2024, 3, 19, 21, tzinfo=UTC)
    with pytest.raises(ValueError):
        dates.parse_date("2023-02-29")
    with pytest.raises(ValueError, match="UTC offset"):
        dates.parse_datetime("2024-03-20T00:30:00")


@pytest.mark.parametrize(
    ("language", "region", "value"),
    [
        ("ar", "EG", "٢٠ مارس ٢٠٢٤"),
        ("de", "DE", "20. März 2024"),
        ("en", "GB", "20 March 2024"),
        ("es", "ES", "20 de marzo de 2024"),
        ("fa", "IR", "۲۰ مارس ۲۰۲۴"),
        ("fr", "FR", "20 mars 2024"),
        ("hi", "IN", "20 मार्च 2024"),
        ("ja", "JP", "2024年3月20日"),
        ("pt", "BR", "20 de março de 2024"),
        ("ru", "RU", "20 марта 2024"),
        ("tr", "TR", "20 Mart 2024"),
        ("zh-Hant", "TW", "2024年3月20日"),
    ],
)
def test_human_dates_with_explicit_language(
    language: str, region: str, value: str
) -> None:
    pytest.importorskip("dateparser")
    from papilio_tools.locale.dates.human import Parser

    parser = Parser(language, region=region)
    assert parser.parse_date(value) == date(2024, 3, 20)


def test_localized_clock_and_unambiguous_relative_reference() -> None:
    pytest.importorskip("dateparser")
    from papilio_tools.locale.dates.human import Parser

    assert Parser("ar", region="EG").parse_time("٢:٣٠ م") == time(14, 30)
    assert Parser("ja", region="JP").parse_time("午後2時30分") == time(14, 30)
    assert Parser("en", region="GB").parse_date("03/04/2024") == date(2024, 4, 3)
    english = Parser("en", region="US")
    assert english.parse_date("03/04/2024") == date(2024, 3, 4)
    with pytest.raises(ValueError):
        english.parse_date("March 2024")
    with pytest.raises(ValueError):
        english.parse_time("foo 2:30")
    assert english.parse_time("March 20 2024 at 2:30") == time(2, 30)
    with pytest.raises(ValueError):
        english.parse_time("March 20 2024")
    with pytest.raises(ValueError):
        english.parse_date("tomorrow")
    reference = datetime(2024, 3, 20, 12, 30, tzinfo=ZoneInfo("Europe/Paris"))
    french = Parser("fr", region="FR", relative_to=reference)
    assert french.parse("demain") == reference + timedelta(days=1)


def test_native_timezone_checks_and_month_arithmetic() -> None:
    pytest.importorskip("dateparser")
    from papilio_tools.locale.dates.adjust import add_months
    from papilio_tools.locale.dates.human import Parser
    from papilio_tools.locale.dates.timezone import localize

    zone = "Europe/Berlin"
    with pytest.raises(ValueError, match="does not exist"):
        localize(datetime(2024, 3, 31, 2, 30), zone)
    with pytest.raises(ValueError, match="ambiguous"):
        localize(datetime(2024, 10, 27, 2, 30), zone)
    wall = datetime(2024, 10, 27, 2, 30)
    assert localize(wall, zone, fold=0).utcoffset() == timedelta(hours=2)
    assert localize(wall, zone, fold=1).utcoffset() == timedelta(hours=1)
    english = Parser("en", timezone=zone)
    assert english.parse("27 October 2024 02:30", fold=1).utcoffset() == timedelta(
        hours=1
    )
    assert english.parse("2024-03-20 12:00+00:00").hour == 13
    assert assert_type(add_months(date(2024, 1, 31), 1), date) == date(2024, 2, 29)
    stamp = datetime(2023, 1, 31, 3, 30, tzinfo=UTC)
    assert assert_type(add_months(stamp, 1), datetime) == stamp.replace(month=2, day=28)


def test_jalali_timestamps_preserve_time_zone_and_microseconds() -> None:
    pytest.importorskip("persiantools")
    from papilio_tools.locale.fa import jalali

    instant = datetime(2024, 3, 19, 21, 0, 0, 123456, tzinfo=UTC)
    pattern = "%Y/%m/%d %H:%M:%S.%f%z"
    local = jalali.format_datetime(instant, timezone="Asia/Tehran", pattern=pattern)
    assert local == "۱۴۰۳/۰۱/۰۱ ۰۰:۳۰:۰۰.۱۲۳۴۵۶+۰۳۳۰"
    assert jalali.parse_datetime(local, pattern=pattern) == instant
    assert jalali.parse_datetime(local, pattern=pattern).utcoffset() == timedelta(
        hours=3, minutes=30
    )
    with pytest.raises(ValueError, match="timezone-aware"):
        jalali.format_datetime(instant.replace(tzinfo=None), timezone="Asia/Tehran")
