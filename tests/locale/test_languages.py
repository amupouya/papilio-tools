from datetime import date
from decimal import Decimal
from io import BytesIO
from typing import Annotated, assert_type

import pytest


def test_persian_writing_and_jalali_dates() -> None:
    pytest.importorskip("persiantools")
    from papilio_tools.locale import fa
    from papilio_tools.locale.fa import jalali

    assert fa.normalize_letters("علي‌رضا") == "علی‌رضا"
    assert fa.number_to_words(42) == "چهل و دو"
    day = assert_type(jalali.parse(" ۱۴۰۳/۰۱/٠۱ "), date)
    assert day == date(2024, 3, 20)
    assert jalali.format(day) == "۱۴۰۳/۰۱/۰۱"
    assert jalali.format(day, digits="en") == "1403/01/01"
    assert jalali.parse("۱۵ مرداد ۱۴۰۳", pattern="%d %B %Y") == date(2024, 8, 5)
    assert (
        jalali.format(date(2024, 8, 5), pattern="%d %B %Y", digits="en")
        == "15 مرداد 1403"
    )
    with pytest.raises(ValueError):
        jalali.parse("۱۴۰۲/۱۲/۳۰")


def test_arabic_transformations_are_independent() -> None:
    pytest.importorskip("pyarabic")
    from papilio_tools.locale import ar

    assert ar.strip_tashkeel("الْعَرَبِيَّةُ") == "العربية"
    assert ar.normalize_ligatures("ﻻ") == "لا"
    assert ar.normalize_hamza("سئل") == "سءل"


def test_english_nouns_and_words() -> None:
    pytest.importorskip("inflect")
    from papilio_tools.locale import en

    assert en.plural("person", count=1) == "person"
    assert en.plural("person", count=2) == "people"
    assert en.ordinal(21) == "21st"
    assert en.number_to_words(42) == "forty-two"


def test_japanese_kana_and_character_widths() -> None:
    pytest.importorskip("jaconv")
    from papilio_tools.locale import ja

    assert ja.to_hiragana("カタカナ") == "かたかな"
    assert ja.to_katakana("かたかな") == "カタカナ"
    assert ja.to_full_width("ｶﾀｶﾅ42", digits=True) == "カタカナ４２"
    assert ja.to_half_width("カタカナ４２", digits=True) == "ｶﾀｶﾅ42"


def test_chinese_script_and_regional_vocabulary() -> None:
    pytest.importorskip("opencc")
    from papilio_tools.locale import zh

    traditional = zh.Converter("s2t")
    assert traditional.convert("汉字") == "漢字"
    assert traditional.convert("软件") == "軟件"
    assert zh.Converter("s2twp").convert("软件") == "軟體"
    assert zh.Converter("t2s").convert("漢字") == "汉字"


def test_french_german_and_spanish_amount_words() -> None:
    pytest.importorskip("num2words")
    from papilio_tools.locale import de, es, fr

    amount = Decimal("12.34")
    assert fr.number_to_words(21) == "vingt et un"
    assert fr.ordinal(21) == "vingt et unième"
    assert fr.amount_to_words(amount, "EUR") == "douze euros et trente-quatre centimes"
    assert de.number_to_words(21) == "einundzwanzig"
    assert de.ordinal(21) == "einundzwanzigste"
    assert de.amount_to_words(amount, "EUR") == "zwölf Euro und vierunddreißig Cent"
    assert es.number_to_words(21) == "veintiuno"
    assert es.ordinal(1) == "primero"
    assert (
        es.amount_to_words(amount, "EUR") == "doce euros con treinta y cuatro céntimos"
    )


def test_portuguese_regions_and_turkish_words() -> None:
    pytest.importorskip("num2words")
    from papilio_tools.locale import pt, tr

    amount = Decimal("12.34")
    assert (
        pt.amount_to_words(amount, region="PT")
        == "doze euros e trinta e quatro cêntimos"
    )
    assert (
        pt.amount_to_words(amount, region="BR")
        == "doze reais e trinta e quatro centavos"
    )
    assert pt.number_to_words(21, region="BR") == "vinte e um"
    assert pt.ordinal(21) == "vigésimo primeiro"
    assert tr.number_to_words(21) == "yirmibir"
    assert tr.ordinal(21) == "yirmibirinci"


def test_russian_lemmas_and_inflection() -> None:
    pytest.importorskip("pymorphy3")
    from papilio_tools.locale import ru

    analyzer = ru.Analyzer()
    assert analyzer.lemmas("котов")[0] == "кот"
    assert analyzer.inflect("кот", "plur", "gent") == "котов"


def test_hindi_number_words() -> None:
    pytest.importorskip("indic_numtowords")
    from papilio_tools.locale import hi

    assert hi.number_to_words(150) == "एक सौ पचास"
    assert hi.number_to_words(100_000) == "एक लाख"
    with pytest.raises(ValueError, match="non-negative"):
        hi.number_to_words(-1)


def test_excel_applies_locale_tools_at_field_boundaries() -> None:
    pytest.importorskip("persiantools")
    pytest.importorskip("openpyxl")
    pytest.importorskip("xlsxwriter")
    pytest.importorskip("pydantic")
    from openpyxl import Workbook
    from pydantic import AfterValidator, BaseModel, field_validator

    from papilio_tools import excel
    from papilio_tools.locale import fa
    from papilio_tools.locale.fa import jalali
    from papilio_tools.locale.text import ascii_digits

    class Order(BaseModel):
        code: Annotated[str, AfterValidator(ascii_digits), excel.Col("Code")]
        name: Annotated[str, AfterValidator(fa.normalize_letters), excel.Col("Name")]
        ordered_on: Annotated[date, excel.Col("Date")]

        @field_validator("ordered_on", mode="before")
        @classmethod
        def as_date(cls, value: object) -> date:
            if not isinstance(value, str):
                raise ValueError("Expected a Jalali date as text.")
            return jalali.parse(value)

    workbook = Workbook()
    sheet = workbook.active
    assert sheet is not None
    sheet.title = "Orders"
    sheet.append(["Code", "Name", "Date"])
    sheet.append(["۰۰١۲", "علي‌رضا", "۱۴۰۳/۰۱/٠۱"])
    sheet.append(["۰۰۱۳", "رضا", "۱۴۰۲/۱۲/۳۰"])
    stream = BytesIO()
    workbook.save(stream)
    workbook.close()
    stream.seek(0)

    result = excel.Excel().scan(stream, sheet=excel.Sheet("Orders", Order))
    assert [record.model_dump() for record in result.records] == [
        {"code": "0012", "name": "علی‌رضا", "ordered_on": date(2024, 3, 20)}
    ]
    assert [(issue.row, issue.column) for issue in result.issues] == [(3, "C")]
