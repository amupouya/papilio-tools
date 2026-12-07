from asyncio import run
from collections.abc import AsyncIterator
from pathlib import Path
from typing import assert_type

import pytest

pytest.importorskip("pydantic")
pytest.importorskip("anyio")

from pydantic import BaseModel, Field, ValidationError  # noqa: E402

from papilio_tools.jsonl import Jsonl  # noqa: E402


class Event(BaseModel):
    message: str
    counts: dict[str, int] = Field(alias="totals")


EVENT = Event(message="خط اول\nخط دوم", totals={"orders": 5})


def test_streaming_read_keeps_native_error_and_line(tmp_path: Path) -> None:
    path = tmp_path / "events.jsonl"
    jsonl = Jsonl(Event)
    jsonl.write(path, [EVENT, EVENT])
    assert len(path.read_text(encoding="utf-8").splitlines()) == 2

    with path.open("a", encoding="utf-8") as file:
        file.write("invalid")
    with jsonl.iter_read(path) as rows:
        assert assert_type(next(rows), Event) == EVENT
        assert next(rows) == EVENT
        with pytest.raises(ValidationError) as failure:
            next(rows)
    assert failure.value.errors()[0]["type"] == "json_invalid"
    assert failure.value.__notes__ == [f"{path}, line 3"]


def test_async_streams_can_be_copied_and_failed_write_keeps_file(
    tmp_path: Path,
) -> None:
    source = tmp_path / "events.jsonl"
    destination = tmp_path / "copy.jsonl"
    jsonl = Jsonl(Event)

    async def broken() -> AsyncIterator[Event]:
        yield EVENT
        raise RuntimeError("record source failed")

    async def exercise() -> None:
        await jsonl.write_async(source, [EVENT])
        async with jsonl.iter_read_async(source) as rows:
            await jsonl.write_async(destination, rows)
        async with jsonl.iter_read_async(destination) as rows:
            assert assert_type(await anext(rows), Event) == EVENT
        with pytest.raises(StopAsyncIteration):
            await anext(rows)
        with pytest.raises(RuntimeError, match="record source failed"):
            await jsonl.write_async(destination, broken())
        async with jsonl.iter_read_async(destination) as rows:
            assert [row async for row in rows] == [EVENT]

    run(exercise())
