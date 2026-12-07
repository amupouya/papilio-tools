from collections.abc import (
    AsyncGenerator,
    AsyncIterable,
    AsyncIterator,
    Generator,
    Iterable,
    Iterator,
)
from contextlib import aclosing, asynccontextmanager, contextmanager
from os import PathLike, fspath
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Generic, TypeVar

from anyio import Path as AsyncPath
from anyio import TemporaryDirectory as AsyncTemporaryDirectory
from anyio import open_file
from pydantic import BaseModel, ValidationError

T = TypeVar("T", bound=BaseModel)
FilePath = str | PathLike[str]


def _encode(record: BaseModel) -> str:
    return (
        record.model_dump_json(by_alias=True, round_trip=True, warnings="error") + "\n"
    )


class Jsonl(Generic[T]):
    """Read and write one Pydantic model per line."""

    def __init__(self, model: type[T], /) -> None:
        self._validate = model.model_validate_json

    @contextmanager
    def iter_read(self, source: FilePath, /) -> Generator[Iterator[T]]:
        """Stream validated records inside a context manager."""
        with open(source, "rb") as stream:
            yield (
                self._decode(source, number, line)
                for number, line in enumerate(stream, 1)
            )

    def write(self, destination: FilePath, rows: Iterable[T], /) -> None:
        """Write records and replace the destination after the file is complete."""
        path = Path(destination)
        with TemporaryDirectory(dir=path.parent) as work:
            output = Path(work) / path.name
            with output.open("w", encoding="utf-8", newline="") as stream:
                stream.writelines(map(_encode, rows))
            output.replace(path)

    @asynccontextmanager
    async def iter_read_async(
        self, source: FilePath, /
    ) -> AsyncGenerator[AsyncIterator[T]]:
        """Stream validated records from an asynchronous file."""
        async with (
            await open_file(source, "rb") as stream,
            aclosing(self._read_async(source, stream)) as rows,
        ):
            yield rows

    async def write_async(
        self, destination: FilePath, rows: Iterable[T] | AsyncIterable[T], /
    ) -> None:
        """Write records from a regular or async iterable to an asynchronous file."""
        path = Path(destination)
        async with AsyncTemporaryDirectory(dir=str(path.parent)) as work:
            output = AsyncPath(work) / path.name
            async with await output.open("w", encoding="utf-8", newline="") as stream:
                if isinstance(rows, AsyncIterable):
                    async for row in rows:
                        await stream.write(_encode(row))
                else:
                    await stream.writelines(map(_encode, rows))
            await output.replace(path)

    async def _read_async(
        self, source: FilePath, stream: AsyncIterable[bytes]
    ) -> AsyncGenerator[T]:
        number = 0
        async for line in stream:
            number += 1
            yield self._decode(source, number, line)

    def _decode(self, source: FilePath, number: int, line: bytes) -> T:
        try:
            return self._validate(line)
        except ValidationError as error:
            error.add_note(f"{fspath(source)}, line {number}")
            raise
