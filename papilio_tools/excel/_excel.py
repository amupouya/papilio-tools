from collections.abc import Iterator
from contextlib import AbstractContextManager
from typing import TypeVar

from ._errors import RowIssue, Scan
from ._read import read_models
from ._sheet import Sheet, SheetData
from ._template import TemplateData
from ._values import File
from ._write import fill_template, write_sheets

T = TypeVar("T")


class Excel:
    """Read, write, and fill Excel workbooks using reusable model definitions."""

    def read(self, source: File, /, *, sheet: Sheet[T]) -> list[T]:
        """Read and validate a sheet, stopping at the first invalid row."""
        with self.iter_read(source, sheet=sheet) as rows:
            return list(rows)

    def iter_read(
        self, source: File, /, *, sheet: Sheet[T]
    ) -> AbstractContextManager[Iterator[T]]:
        """Open a sheet as a context-managed, incremental model iterator."""
        return read_models(source, sheet)

    def scan(self, source: File, /, *, sheet: Sheet[T]) -> Scan[T]:
        """Read valid models and collect issues from invalid rows."""
        issues: list[RowIssue] = []
        with read_models(source, sheet, issues) as rows:
            records = list(rows)
        return Scan(records, issues)

    def write(self, destination: File, /, *sheets: SheetData) -> None:
        """Write one or more bound sheets to a new workbook."""
        write_sheets(destination, sheets)

    def fill(self, source: File, destination: File, data: TemplateData, /) -> None:
        """Fill the declared cells of a template and save the workbook."""
        fill_template(source, destination, data)
