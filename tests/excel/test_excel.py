from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from io import BytesIO
from pathlib import Path
from typing import Annotated, assert_type

import pytest

pytest.importorskip("openpyxl")
pytest.importorskip("pydantic")
pytest.importorskip("xlsxwriter")

from openpyxl import Workbook, load_workbook  # noqa: E402
from pydantic import BaseModel, Field  # noqa: E402

from papilio_tools import excel  # noqa: E402


class Order(BaseModel):
    code: Annotated[str, excel.Col("Code")] = Field(alias="internal_alias")
    paid: Annotated[bool, excel.Col("Paid")]
    amount: Annotated[Decimal, excel.Col("Amount", number_format="0.00")]
    placed: datetime
    note: str = "absent"


@dataclass
class Refund:
    code: Annotated[str, excel.Col("Code")]


class Invoice(BaseModel):
    number: Annotated[str, excel.Cell("Summary", "B2")]
    total: Annotated[Decimal, excel.Cell("Summary", "E5")]


ORDERS = excel.Sheet("Orders", Order, header=3)
REFUNDS = excel.Sheet("Refunds", Refund)
INVOICE = excel.Template(Invoice)
PLACED = datetime(2026, 12, 7, 9, 15)


def incoming(headers: tuple[str | None, ...]) -> BytesIO:
    workbook = Workbook()
    sheet = workbook.create_sheet("Orders")
    sheet.append(("Order export",))
    sheet.append(())
    sheet.append(headers)
    sheet.append((0, PLACED, "00123", False))
    sheet.append(())
    sheet.append((4, PLACED, "00124", "bad"))
    sheet.append((1.25, PLACED, "00125", True))
    stream = BytesIO()
    workbook.save(stream)
    stream.seek(0)
    return stream


def test_typed_read_scan_and_write(tmp_path: Path) -> None:
    files = excel.Excel()
    source = incoming(("Amount", "placed", "Code", "Paid"))

    with files.iter_read(source, sheet=ORDERS) as records:
        first = next(assert_type(records, Iterator[Order]))
        assert first.code == "00123"
        assert first.paid is False
        assert first.amount == Decimal("0")
        assert first.note == "absent"
    assert next(records, None) is None
    assert not source.closed

    with pytest.raises(excel.RowExc) as invalid:
        files.read(source, sheet=ORDERS)
    issue = invalid.value.issues[0]
    assert (issue.sheet, issue.row, issue.column, issue.field) == (
        "Orders",
        6,
        "D",
        ("paid",),
    )

    scanned = assert_type(files.scan(source, sheet=ORDERS), excel.Scan[Order])
    assert [row.code for row in scanned.records] == ["00123", "00125"]
    assert scanned.issues == [issue]

    target = tmp_path / "report.xlsx"
    orders = ORDERS.data(row for row in scanned.records)
    refunds = REFUNDS.data((Refund("00126"),))
    files.write(target, orders, refunds)
    assert assert_type(files.read(target, sheet=ORDERS), list[Order]) == scanned.records
    assert files.read(target, sheet=REFUNDS) == [Refund("00126")]

    result = load_workbook(target)
    try:
        sheet = result["Orders"]
        assert sheet["A3"].value == "Code"
        assert sheet["C4"].number_format == "0.00"
        assert sheet["A4"].data_type == "s"
    finally:
        result.close()


@pytest.mark.parametrize(
    ("headers", "message"),
    [
        (("Amount", "placed", "Code", "Code"), "duplicate title"),
        (("Amount", None, "Code", "Paid"), "invalid title"),
        (("Amount", "placed", "Code"), "missing columns Paid"),
    ],
)
def test_invalid_headers(headers: tuple[str | None, ...], message: str) -> None:
    files = excel.Excel()
    source = incoming(headers)
    with pytest.raises(excel.HeaderExc, match=message) as invalid:
        files.read(source, sheet=ORDERS)
    assert invalid.value.row == 3


def test_write_formulas_and_text_to_buffer() -> None:
    @dataclass
    class Report:
        text: str
        total: excel.Formula

    report = excel.Sheet("Report", Report)
    data = report.data((Report("=1+1", excel.Formula("=1+1", result=2)),))
    target = BytesIO(b"old data")
    excel.Excel().write(target, data)
    assert not target.closed

    for data_only, formula in ((False, "=1+1"), (True, 2)):
        result = load_workbook(target, data_only=data_only)
        try:
            assert result["Report"]["A2"].value == "=1+1"
            assert result["Report"]["A2"].data_type == "s"
            assert result["Report"]["B2"].value == formula
        finally:
            result.close()


def test_template_fills_typed_cells_and_preserves_format(tmp_path: Path) -> None:
    template = tmp_path / "template.xlsx"
    workbook = Workbook()
    sheet = workbook.create_sheet("Summary")
    sheet["B2"] = "invoice"
    sheet["E5"] = 0
    sheet["E5"].number_format = "0.00"
    sheet["F5"] = "=E5*2"
    workbook.save(template)

    target = tmp_path / "invoice.xlsx"
    invoice = Invoice(number="=literal", total=Decimal("1250.25"))
    excel.Excel().fill(template, target, INVOICE.data(invoice))

    result = load_workbook(target)
    try:
        filled = result["Summary"]
        assert filled["B2"].value == "=literal"
        assert filled["B2"].data_type == "s"
        assert filled["E5"].value == 1250.25
        assert filled["E5"].number_format == "0.00"
        assert filled["F5"].value == "=E5*2"
    finally:
        result.close()


def test_failed_export_preserves_existing_destination(tmp_path: Path) -> None:
    target = tmp_path / "out.xlsx"
    target.write_bytes(b"previous")

    def broken_rows() -> Iterator[Refund]:
        yield Refund("00123")
        raise RuntimeError("loading refunds failed")

    files = excel.Excel()
    with pytest.raises(RuntimeError, match="loading refunds failed"):
        files.write(target, REFUNDS.data(broken_rows()))
    assert target.read_bytes() == b"previous"
    assert list(tmp_path.iterdir()) == [target]


def test_dishka_injects_excel_into_service() -> None:
    pytest.importorskip("dishka")
    from dishka import Provider, Scope, make_container

    from papilio_tools.excel.dishka import ExcelProvider

    class Import:
        def __init__(self, files: excel.Excel) -> None:
            self.files = files

    services = Provider()
    services.provide(Import, scope=Scope.REQUEST)
    container = make_container(ExcelProvider(), services)
    try:
        files = container.get(excel.Excel)
        with container() as request:
            assert request.get(Import).files is files
    finally:
        container.close()
