from dataclasses import dataclass
from typing import Generic, TypeVar

T = TypeVar("T")


class HeaderExc(ValueError):
    """A sheet's header cannot be mapped to its model."""

    def __init__(self, sheet: str, row: int, message: str) -> None:
        self.sheet = sheet
        self.row = row
        super().__init__(f"{sheet!r}, header row {row}: {message}")


@dataclass(frozen=True, slots=True)
class RowIssue:
    sheet: str
    row: int
    column: str | None
    field: tuple[str | int, ...]
    message: str


class RowExc(ValueError):
    """A row failed model validation."""

    def __init__(self, issues: tuple[RowIssue, ...]) -> None:
        self.issues = issues
        first = issues[0]
        location = f"{first.sheet!r}, row {first.row}"
        if first.column is not None:
            location = f"{location}, column {first.column}"
        super().__init__(f"{location}: {first.message}")


@dataclass(slots=True)
class Scan(Generic[T]):
    records: list[T]
    issues: list[RowIssue]
