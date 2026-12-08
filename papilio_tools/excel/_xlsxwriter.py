from collections.abc import Callable, Sequence
from importlib import import_module
from pathlib import Path
from types import TracebackType
from typing import Protocol, TypedDict, cast

from ._values import Formula, OutputValue


class Worksheet(Protocol):
    def write(
        self, row: int, col: int, value: OutputValue, cell_format: object | None
    ) -> int: ...

    def write_formula(
        self,
        row: int,
        col: int,
        formula: str,
        cell_format: object | None,
        value: str | float | int | bool,
    ) -> int: ...

    def write_row(self, row: int, col: int, data: Sequence[OutputValue]) -> int: ...

    def add_write_handler(
        self,
        value_type: type[Formula],
        handler: Callable[["Worksheet", int, int, Formula, object | None], int],
    ) -> None: ...


class Workbook(Protocol):
    def __enter__(self) -> "Workbook": ...
    def __exit__(
        self,
        kind: type[BaseException] | None,
        error: BaseException | None,
        traceback: TracebackType | None,
    ) -> None: ...

    def add_worksheet(self, name: str) -> Worksheet: ...
    def add_format(self, properties: dict[str, str]) -> object: ...


class WorkbookOptions(TypedDict, total=False):
    constant_memory: bool
    strings_to_formulas: bool
    strings_to_urls: bool
    default_date_format: str
    tmpdir: str


new_workbook = cast(
    Callable[[Path, WorkbookOptions], Workbook],
    import_module("xlsxwriter").Workbook,
)
