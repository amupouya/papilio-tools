from collections.abc import Generator
from contextlib import contextmanager
from os import replace
from pathlib import Path
from shutil import copyfileobj
from tempfile import TemporaryDirectory
from typing import BinaryIO

from ._values import File


@contextmanager
def input_file(source: File) -> Generator[BinaryIO]:
    if isinstance(source, (str, Path)):
        with Path(source).open("rb") as stream:
            yield stream
    else:
        yield source


@contextmanager
def output_file(destination: File) -> Generator[Path]:
    path = Path(destination) if isinstance(destination, (str, Path)) else None
    directory = None if path is None else path.parent
    with TemporaryDirectory(dir=directory) as work:
        temporary = Path(work) / "output.xlsx"
        yield temporary
        if isinstance(destination, (str, Path)):
            replace(temporary, destination)
        else:
            destination.seek(0)
            with temporary.open("rb") as stream:
                copyfileobj(stream, destination)
            destination.truncate()
