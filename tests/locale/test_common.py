from pathlib import Path

import pytest

from papilio_tools.locale import messages
from papilio_tools.locale.text import ascii_digits


def test_unicode_decimal_digits_preserve_identifier_text() -> None:
    assert ascii_digits("ID-۰۰١२/৪ ²①") == "ID-0012/4 ²①"
    assert ascii_digits("0012") == "0012"
    assert ascii_digits("علی‌رضا") == "علی‌رضا"
    assert ascii_digits("") == ""


def test_missing_catalog_respects_explicit_fallback(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        messages.load(tmp_path, domain="orders", languages=["fa-IR"])
    catalog = messages.load(tmp_path, domain="orders", languages="fa-IR", fallback=True)
    assert catalog.gettext("Order") == "Order"


def test_catalogs_use_language_order_context_and_native_plurals(tmp_path: Path) -> None:
    pytest.importorskip("babel")
    from babel.messages.catalog import Catalog
    from babel.messages.mofile import write_mo

    russian = Catalog(locale="ru", domain="orders")
    russian.add(("order", "orders"), ("заказ", "заказа", "заказов"))
    russian.add("Open", "Открыть", context="button")
    english = Catalog(locale="en", domain="orders")
    english.add("Open", "Open now", context="status")

    for language, catalog in (("ru", russian), ("en", english)):
        path = tmp_path / language / "LC_MESSAGES" / "orders.mo"
        path.parent.mkdir(parents=True)
        with path.open("wb") as stream:
            write_mo(stream, catalog)

    loaded = messages.load(tmp_path, domain="orders", languages=["ru-RU", "en"])
    assert [loaded.ngettext("order", "orders", n) for n in (1, 2, 5)] == [
        "заказ",
        "заказа",
        "заказов",
    ]
    assert loaded.pgettext("button", "Open") == "Открыть"
    assert loaded.pgettext("status", "Open") == "Open now"
