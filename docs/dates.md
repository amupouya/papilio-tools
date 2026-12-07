# Dates and calendars

Use the standard-library ISO parsers for machine input, the optional
DateParser integration for human input, and an explicit calendar for
non-Gregorian values.

## ISO input

```python
from papilio_tools.locale import dates

day = dates.parse_date("۲۰۲۴-۰۳-۲۰")
clock = dates.parse_time("12:30")
instant = dates.parse_datetime("2024-03-19T21:00:00Z")
```

The ISO parsers accept Unicode decimal digits. A timestamp must include a
UTC offset. A clock time can carry an offset or represent local wall time.

## Dates in human text

```sh
python -m pip install 'papilio-tools[locale-dates]'
```

```python
from datetime import date, time

from papilio_tools.locale.dates.human import Parser

german = Parser("de", region="DE")
assert german.parse_date("20. März 2024") == date(2024, 3, 20)
arabic = Parser("ar", region="EG")
assert arabic.parse_time("٢:٣٠ م") == time(14, 30)
```

Create one parser per known source language and optional region.
`parse` returns a `datetime`. Use `parse_date` to get its date and
`parse_time` to read a standalone clock or the clock in a timestamp.
Invalid or incomplete dates raise
`ValueError`. Pass `relative_to` as an aware datetime to enable
expressions such as “tomorrow” with a fixed reference.

Configure `timezone="Europe/Berlin"` to apply a named zone to parsed
datetimes without an offset and to display offset-bearing inputs in that
zone. Nonexistent wall times raise `ValueError`. For a repeated wall
time, pass `fold=0` for the first occurrence or `fold=1` for the second.
Without a configured zone or an explicit offset, parsed datetimes are
naive. Local clock parsing retains an offset supplied in the text.

Use `dates.timezone.localize` to validate and attach a zone to a
pre-existing naive datetime. Use `dates.adjust.add_months` for
Gregorian month arithmetic with dateutil's month-end clamping. For
example, one month after January 31, 2024 is February 29, 2024.

## Displaying ranges

`Locale.date_range` and `Locale.datetime_range` use Babel's CLDR range
patterns. The optional `skeleton` selects which fields are displayed.
Datetime endpoints must be timezone-aware and are displayed in the
formatter's configured zone. Date ranges use calendar days.

## Selecting a calendar

```sh
python -m pip install 'papilio-tools[locale-calendars]'
```

Select an individual extra when you only need one calendar backend.
`locale-all` includes the calendar and human date integrations.

| Calendar | Import under `papilio_tools.locale` | Extra |
| --- | --- | --- |
| Gregorian and ISO | `dates` | Standard library |
| Jalali | `fa.jalali` | `locale-fa` |
| Hijri Umm al-Qura | `calendars.hijri` | `locale-calendar-hijri` |
| Japanese eras | `calendars.japanese` | `locale-calendar-japanese` |
| Chinese lunar | `calendars.chinese` | `locale-calendar-chinese` |
| Saka, Hebrew, tabular Islamic, Julian, Coptic | `calendars.civil.CivilCalendar` | `locale-calendar-civil` |

```python
from datetime import date

from papilio_tools.locale.calendars import chinese, hijri, japanese
from papilio_tools.locale.calendars.civil import CivilCalendar
from papilio_tools.locale.fa import jalali

assert hijri.parse("۱۴۴۵/۰۹/۰۱") == date(2024, 3, 11)
assert japanese.parse("令和元年5月1日") == date(2019, 5, 1)
assert chinese.to_date(2023, 2, 1, leap_month=True) == date(2023, 3, 22)
assert CivilCalendar("saka").parse("1945-12-30") == date(2024, 3, 20)

instant = jalali.parse_datetime("۱۴۰۳/۰۱/۰۱ ۰۰:۳۰:۰۰+۰۳۳۰")
assert jalali.format_datetime(instant, digits="en") == "1403/01/01 00:30:00+0330"
```

Jalali timestamps use PersianTools patterns, including `%z` for an
offset and `%f` for fractional seconds. When formatting an aware
timestamp, `timezone=` converts it before selecting its Jalali calendar day.
An explicit wall-time pattern can be used without `%z`.

The Umm al-Qura backend covers Gregorian dates from August 1, 1924 through
November 16, 2077. The Chinese lunar backend covers lunar years
1900 through 2099 and exposes its leap-month flag on the native result.
For Hebrew dates, Convertdate uses Nisan as month 1. Its numeric Islamic
calendar is tabular. Japanese parsing requires a unique era match.
