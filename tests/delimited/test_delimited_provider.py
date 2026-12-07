from pathlib import Path

import pytest


def test_provider_configures_each_model(tmp_path: Path) -> None:
    pytest.importorskip("dishka")
    pytest.importorskip("aiocsv")
    from dishka import make_container
    from pydantic import BaseModel

    from papilio_tools.delimited import Delimited
    from papilio_tools.delimited.dishka import DelimitedProvider

    class Order(BaseModel):
        code: str
        amount: int

    class Customer(BaseModel):
        name: str

    container = make_container(DelimitedProvider(delimiter="\t"))
    try:
        orders = container.get(Delimited[Order])
        assert orders is container.get(Delimited[Order])
        customers = container.get(Delimited[Customer])
        assert customers is container.get(Delimited[Customer])

        path = tmp_path / "orders.tsv"
        order = Order(code="0012", amount=4)
        orders.write(path, [order])
        assert path.read_text(encoding="utf-8").startswith("code\tamount")
        assert orders.read(path) == [order]
    finally:
        container.close()
