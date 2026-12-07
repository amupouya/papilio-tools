from collections.abc import Iterable
from csv import DictReader, DictWriter
from os import PathLike
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Generic, TypeVar

from aiocsv import AsyncDictReader, AsyncDictWriter
from anyio import Path as AsyncPath
from anyio import TemporaryDirectory as AsyncTemporaryDirectory
from anyio import open_file
from pydantic import BaseModel

T = TypeVar("T", bound=BaseModel)
FilePath = str | PathLike[str]


def _dump(row: BaseModel) -> dict[str, object]:
    return row.model_dump(mode="json", by_alias=True, warnings="error")


class Delimited(Generic[T]):
    """Read and write delimited files using one Pydantic model."""

    def __init__(
        self, model: type[T], /, *, delimiter: str = ",", encoding: str = "utf-8"
    ) -> None:
        self._validate = model.model_validate
        self._columns = tuple(
            field.serialization_alias or name
            for name, field in model.model_fields.items()
        )
        self._delimiter = delimiter
        self._encoding = encoding

    def read(self, source: FilePath, /) -> list[T]:
        """Read a file and validate each row."""
        with open(source, encoding=self._encoding, newline="") as stream:
            rows = DictReader(stream, delimiter=self._delimiter, strict=True)
            return list(map(self._validate, rows))

    def write(self, destination: FilePath, rows: Iterable[T], /) -> None:
        """Write rows and replace the destination after the file is complete."""
        path = Path(destination)
        with TemporaryDirectory(dir=path.parent) as work:
            output = Path(work) / path.name
            with output.open("w", encoding=self._encoding, newline="") as stream:
                writer = DictWriter(
                    stream,
                    self._columns,
                    delimiter=self._delimiter,
                    extrasaction="ignore",
                )
                writer.writeheader()
                writer.writerows(map(_dump, rows))
            output.replace(path)

    async def read_async(self, source: FilePath, /) -> list[T]:
        """Read and validate rows using an asynchronous file."""
        async with await open_file(
            source, encoding=self._encoding, newline=""
        ) as stream:
            rows = AsyncDictReader(stream, delimiter=self._delimiter, strict=True)
            return [self._validate(row) async for row in rows]

    async def write_async(self, destination: FilePath, rows: Iterable[T], /) -> None:
        """Write rows using an asynchronous file."""
        path = Path(destination)
        async with AsyncTemporaryDirectory(dir=str(path.parent)) as work:
            output = AsyncPath(work) / path.name
            async with await output.open(
                "w", encoding=self._encoding, newline=""
            ) as stream:
                writer = AsyncDictWriter(
                    stream,
                    self._columns,
                    delimiter=self._delimiter,
                    extrasaction="ignore",
                )
                await writer.writeheader()
                await writer.writerows(map(_dump, rows))
            await output.replace(path)
