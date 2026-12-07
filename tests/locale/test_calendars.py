from datetime import date

import pytest


def test_umm_al_qura_dates_and_month_names() -> None:
    pytest.importorskip("hijridate")
    from papilio_tools.locale.calendars import hijri

    day = date(2024, 3, 11)
    assert hijri.parse("۱۴۴۵/۰۹/۰۱") == day
    assert hijri.to_date(1445, 9, 1) == day
    assert hijri.format(day) == "1445-09-01"
    assert hijri.from_date(day).month_name("ar") == "رمضان"
    with pytest.raises(ValueError):
        hijri.to_date(1445, 13, 1)
    with pytest.raises(OverflowError):
        hijri.from_date(date(1900, 1, 1))


def test_japanese_dates_validate_era_boundaries() -> None:
    pytest.importorskip("japanera")
    from papilio_tools.locale.calendars import japanese

    assert japanese.parse("令和元年5月1日") == date(2019, 5, 1)
    assert japanese.parse("平成31年4月30日") == date(2019, 4, 30)
    sample = date(2024, 3, 20)
    assert japanese.parse(japanese.format(sample)) == sample
    with pytest.raises(ValueError):
        japanese.parse("平成31年5月1日")


def test_chinese_dates_distinguish_regular_and_leap_months() -> None:
    pytest.importorskip("lunardate")
    from papilio_tools.locale.calendars import chinese

    day = date(2023, 3, 22)
    fields = chinese.from_date(day)
    assert (fields.year, fields.month, fields.day, fields.is_leap_month) == (
        2023,
        2,
        1,
        True,
    )
    assert chinese.to_date(2023, 2, 1, leap_month=True) == day
    assert chinese.to_date(2023, 2, 1) != day
    with pytest.raises(ValueError):
        chinese.to_date(2023, 3, 1, leap_month=True)
    with pytest.raises(ValueError):
        chinese.from_date(date(1900, 1, 30))
    with pytest.raises(ValueError):
        chinese.from_date(date(2100, 12, 31))


@pytest.mark.filterwarnings(
    "ignore:month_days is deprecated:DeprecationWarning:convertdate.hebrew"
)
def test_civil_calendar_engines_round_trip_and_reject_invalid_fields() -> None:
    pytest.importorskip("convertdate")
    from papilio_tools.locale.calendars.civil import CivilCalendar

    day = date(2024, 3, 20)
    samples = (
        (CivilCalendar("hebrew"), "5784-13-10"),
        (CivilCalendar("saka"), "1945-12-30"),
        (CivilCalendar("islamic"), "1445-09-10"),
        (CivilCalendar("julian"), "2024-03-07"),
        (CivilCalendar("coptic"), "1740-07-11"),
    )
    for calendar, expected in samples:
        assert calendar.format(day) == expected
        assert calendar.parse(expected) == day
        assert calendar.to_date(*calendar.from_date(day)) == day

    assert CivilCalendar("saka").parse("१९४५/१२/३०") == day
    with pytest.raises(ValueError):
        CivilCalendar("saka").parse("1945-13-01")
    with pytest.raises(ValueError):
        CivilCalendar("hebrew").parse("5783-13-01")
    with pytest.raises(ValueError):
        CivilCalendar("julian").parse("2024-02-30")
