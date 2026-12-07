from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from decimal import Decimal
from pathlib import Path
from typing import BinaryIO, TypeAlias


@dataclass(frozen=True, slots=True)
class Formula:
    """An explicit Excel formula with an optional cached result."""

    text: str
    result: str | float | int | bool | None = None

    def __post_init__(self) -> None:
        if not self.text.startswith("="):
            raise ValueError("An Excel formula must start with '='.")


CellValue: TypeAlias = (
    str | bool | int | float | Decimal | datetime | date | time | timedelta | None
)
OutputValue: TypeAlias = CellValue | Formula
File: TypeAlias = str | Path | BinaryIO
