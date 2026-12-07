from collections.abc import Generator, Iterator
from contextlib import closing, contextmanager
from typing import TypeVar, cast

from openpyxl import load_workbook
from openpyxl.chartsheet import Chartsheet
from openpyxl.worksheet._read_only import ReadOnlyWorksheet
from openpyxl.worksheet.worksheet import Worksheet

from ._errors import HeaderExc, RowIssue
from ._files import input_file
from ._sheet import Sheet
from ._values import File

T = TypeVar("T")


@contextmanager
def read_models(
    source: File, sheet: Sheet[T], issues: list[RowIssue] | None = None
) -> Generator[Iterator[T]]:
    with input_file(source) as stream:
        workbook = load_workbook(stream, read_only=True, data_only=True)
        try:
            try:
                worksheet = cast(
                    Worksheet | ReadOnlyWorksheet | Chartsheet, workbook[sheet.name]
                )
            except KeyError as error:
                raise HeaderExc(sheet.name, sheet.header, "sheet not found") from error
            if isinstance(worksheet, Chartsheet):
                raise HeaderExc(sheet.name, sheet.header, "expected a worksheet")

            rows = worksheet.iter_rows(min_row=sheet.header, values_only=True)
            with closing(rows), closing(sheet.decode(rows, issues)) as records:
                yield records
        finally:
            workbook.close()
