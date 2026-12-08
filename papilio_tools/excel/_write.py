from pathlib import Path
from typing import cast

from openpyxl import load_workbook
from openpyxl.chartsheet import Chartsheet
from openpyxl.worksheet.worksheet import Worksheet

from ._files import input_file, output_file
from ._sheet import SheetData
from ._template import TemplateData
from ._values import File, Formula
from ._xlsxwriter import Workbook, WorkbookOptions, new_workbook
from ._xlsxwriter import Worksheet as OutputWorksheet


def write_sheets(destination: File, sheets: tuple[SheetData, ...]) -> None:
    if not sheets:
        raise ValueError("An Excel workbook requires at least one sheet.")

    with output_file(destination) as temporary:
        options: WorkbookOptions = {
            "constant_memory": True,
            "strings_to_formulas": False,
            "strings_to_urls": False,
            "default_date_format": "yyyy-mm-dd hh:mm:ss",
            "tmpdir": str(temporary.parent),
        }
        with new_workbook(temporary, options) as workbook:
            for sheet in sheets:
                _write_sheet(workbook, sheet)


def _write_sheet(workbook: Workbook, sheet: SheetData) -> None:
    worksheet = workbook.add_worksheet(sheet.name)
    worksheet.add_write_handler(Formula, _write_formula)
    formats = tuple(
        workbook.add_format({"num_format": column.number_format})
        if column.number_format is not None
        else None
        for column in sheet.columns
    )
    headers = tuple(column.name for column in sheet.columns)
    if worksheet.write_row(sheet.header - 1, 0, headers) != 0:
        raise ValueError(f"Cannot write the header for sheet {sheet.name!r}.")

    formatted = any(cell_format is not None for cell_format in formats)
    write = worksheet.write
    write_row = worksheet.write_row
    for row_index, row in enumerate(sheet.rows, start=sheet.header):
        if row_index >= 1_048_576:
            raise ValueError(f"Sheet {sheet.name!r} exceeds Excel's row limit.")
        if not formatted:
            if write_row(row_index, 0, row) != 0:
                raise ValueError(f"Cannot write {sheet.name!r}, row {row_index + 1}.")
            continue
        for column_index, (value, cell_format) in enumerate(zip(row, formats)):
            status = write(row_index, column_index, value, cell_format)
            if status != 0:
                raise ValueError(
                    f"Cannot write {sheet.name!r}, row {row_index + 1}, "
                    f"column {column_index + 1}."
                )


def _write_formula(
    worksheet: OutputWorksheet,
    row: int,
    column: int,
    formula: Formula,
    cell_format: object | None = None,
) -> int:
    result = "" if formula.result is None else formula.result
    return worksheet.write_formula(row, column, formula.text, cell_format, result)


def fill_template(source: File, destination: File, data: TemplateData) -> None:
    if isinstance(source, (str, Path)) and Path(source).suffix.lower() != ".xlsx":
        raise ValueError("An Excel template must be an .xlsx file.")
    with input_file(source) as stream:
        workbook = load_workbook(stream, rich_text=True)
    try:
        for location, value in data.cells:
            worksheet = cast(Worksheet | Chartsheet, workbook[location.sheet])
            if isinstance(worksheet, Chartsheet):
                raise ValueError(f"{location.sheet!r} is not a worksheet.")
            if isinstance(value, Formula):
                worksheet[location.address] = value.text
            else:
                worksheet[location.address] = value
                if isinstance(value, str):
                    worksheet[location.address].data_type = "s"
        with output_file(destination) as temporary:
            workbook.save(temporary)
    finally:
        workbook.close()
