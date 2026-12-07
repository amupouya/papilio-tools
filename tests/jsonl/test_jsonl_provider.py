from asyncio import run

import pytest


def test_jsonl_provider_in_an_async_container() -> None:
    pytest.importorskip("dishka")
    pytest.importorskip("anyio")
    pytest.importorskip("pydantic")
    from dishka import make_async_container
    from pydantic import BaseModel

    from papilio_tools.jsonl import Jsonl
    from papilio_tools.jsonl.dishka import JsonlProvider

    class Event(BaseModel):
        name: str

    async def exercise() -> None:
        container = make_async_container(JsonlProvider())
        try:
            events = await container.get(Jsonl[Event])
            assert events is await container.get(Jsonl[Event])
        finally:
            await container.close()

    run(exercise())
