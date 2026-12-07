from asyncio import run
from collections.abc import Iterator
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import assert_type

import pytest

pytest.importorskip("aiocsv")

from pydantic import BaseModel, Field, ValidationError  # noqa: E402

from papilio_tools.delimited import Delimited  # noqa: E402


class Order(BaseModel):
    code: str = Field(alias="Order ID")
    amount: Decimal
    ordered_on: date
    note: str


ORDER = Order(
    **{"Order ID": "0012"},
    amount=Decimal("12.30"),
    ordered_on=date(2026, 12, 7),
    note="متن\nردیف دوم",
)


def test_typed_csv(tmp_path: Path) -> None:
    orders = Delimited(Order)
    path = tmp_path / "orders.csv"
    orders.write(path, [ORDER])
    assert path.read_text(encoding="utf-8").startswith(
        "Order ID,amount,ordered_on,note"
    )
    assert assert_type(orders.read(path), list[Order]) == [ORDER]

    path.write_text("Order ID,amount,ordered_on,note\n0012,bad,2026-12-07,a\n")
    with pytest.raises(ValidationError) as failure:
        orders.read(path)
    assert failure.value.errors()[0]["loc"] == ("amount",)


def test_async_tsv(tmp_path: Path) -> None:
    orders = Delimited(Order, delimiter="\t")
    path = tmp_path / "orders.tsv"

    def broken() -> Iterator[Order]:
        yield ORDER
        raise RuntimeError("record source failed")

    async def exercise() -> None:
        await orders.write_async(path, [ORDER])
        assert path.read_text(encoding="utf-8").startswith(
            "Order ID\tamount\tordered_on\tnote"
        )
        assert assert_type(await orders.read_async(path), list[Order]) == [ORDER]
        with pytest.raises(RuntimeError, match="record source failed"):
            await orders.write_async(path, broken())
        assert await orders.read_async(path) == [ORDER]

    run(exercise())
