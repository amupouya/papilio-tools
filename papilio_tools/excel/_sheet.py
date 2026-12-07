from collections.abc import Generator, Iterable, Iterator
from dataclasses import dataclass
from typing import Generic, TypeVar

from pydantic import TypeAdapter

from ._errors import RowIssue
from ._model import model_fields, projection
from ._rows import ReadColumn, decode_rows
from ._values import OutputValue

T = TypeVar("T")


@dataclass(frozen=True, slots=True)
class Col:
    """Set a field's Excel header or display number format."""

    name: str | None = None
    number_format: str | None = None


@dataclass(frozen=True, slots=True)
class SheetData:
    name: str
    header: int
    columns: tuple[Col, ...]
    rows: Iterable[tuple[OutputValue, ...]]


class Sheet(Generic[T]):
    """Compile the input and output mapping for one model and sheet."""

    def __init__(self, name: str, model: type[T], *, header: int = 1) -> None:
        if not 1 <= header <= 1_048_576:
            raise ValueError("The Excel header row must be between 1 and 1048576.")

        fields = model_fields(model)
        if not fields or len(fields) > 16_384:
            raise ValueError("An Excel model must define between 1 and 16384 fields.")

        columns: list[Col] = []
        input_columns: list[ReadColumn] = []
        labels: set[str] = set()
        default = Col()
        for field in fields:
            annotation = next(
                (item for item in field.metadata if isinstance(item, Col)), default
            )
            label = field.name if annotation.name is None else annotation.name.strip()
            if not label:
                raise ValueError(f"Empty Excel header for field {field.name!r}.")
            if label in labels:
                raise ValueError(f"Duplicate model headers for sheet {name!r}.")
            labels.add(label)
            columns.append(Col(label, annotation.number_format))
            input_columns.append(ReadColumn(field.name, label, field.required))

        self._name = name
        self._header = header
        self._columns = tuple(columns)
        self._input_columns = tuple(input_columns)
        names = tuple(field.name for field in fields)
        self._project = projection(names)
        self._adapter: TypeAdapter[T] = TypeAdapter(model)

    @property
    def name(self) -> str:
        return self._name

    @property
    def header(self) -> int:
        return self._header

    def data(self, rows: Iterable[T], /) -> SheetData:
        """Bind model instances to the output without consuming the rows."""
        values = map(self._project, rows)
        return SheetData(self.name, self.header, self._columns, values)

    def decode(
        self,
        rows: Iterator[tuple[object, ...]],
        issues: list[RowIssue] | None = None,
    ) -> Generator[T]:
        """Decode workbook rows that start with this sheet's header."""
        return decode_rows(
            rows, self._input_columns, self._adapter, self.name, self.header, issues
        )
