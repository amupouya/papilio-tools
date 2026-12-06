import asyncio
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from contextlib import aclosing
from contextvars import ContextVar
from os import getpid
from threading import Event, get_ident
from typing import assert_type

import pytest

from papilio_tools.asyncio import process, thread


def test_threads_forward_arguments_and_context() -> None:
    label = ContextVar[str]("label")

    def read_label(value: int, /, *, suffix: str) -> tuple[int, str]:
        return get_ident(), f"{label.get()}{value}{suffix}"

    async def check() -> None:
        label.set("report")
        default = await thread.run(read_label, 1, suffix=".csv")
        default_id, default_name = assert_type(default, tuple[int, str])
        assert default_id != get_ident()
        assert default_name == "report1.csv"

        async with thread.pool(1) as pool:
            dedicated = await thread.run_in(pool, read_label, 2, suffix=".csv")
            dedicated_id, dedicated_name = assert_type(dedicated, tuple[int, str])
            assert dedicated_id != default_id
            assert dedicated_name == "report2.csv"

        with pytest.raises(RuntimeError, match="shutdown"):
            await thread.run_in(pool, read_label, 3, suffix=".csv")

    asyncio.run(check())


def test_spawned_process_returns_results_reuses_workers_and_propagates_errors() -> None:
    async def check() -> None:
        async with process.pool(1) as pool:
            worker = await process.run(pool, getpid)
            result = await process.run(pool, pow, 2, 5, mod=7)
            assert worker != getpid()
            assert result == 4

            with pytest.raises(ValueError):
                await process.run(pool, int, "invalid integer")

            results = await process.map(pool, abs, [-3, -1, -2], limit=2)
            assert assert_type(results, list[int]) == [3, 1, 2]
            assert await process.run(pool, getpid) == worker

        with pytest.raises(RuntimeError, match="shutdown"):
            await process.run(pool, getpid)

    asyncio.run(check())


def test_thread_stream_has_backpressure_and_preserves_input_order() -> None:
    consumed: list[int] = []

    def source() -> Iterator[int]:
        for value in (3, 1, 2, 4):
            consumed.append(value)
            yield value

    async def check() -> None:
        async with thread.pool(2) as pool:
            stream = thread.imap(str, source(), limit=2, executor=pool)
            assert consumed == []
            async with aclosing(stream):
                assert await anext(stream) == "3"
                assert consumed == [3, 1]
                assert await anext(stream) == "1"
                assert consumed == [3, 1]
                assert await anext(stream) == "2"
                assert consumed == [3, 1, 2, 4]

            assert await thread.map(abs, [], limit=2, executor=pool) == []
            with pytest.raises(ValueError, match="limit"):
                await thread.map(abs, [-1], limit=0)
            with pytest.raises(ExceptionGroup) as errors:
                await thread.map(int, ["invalid"], limit=1)
            assert errors.value.subgroup(ValueError) is not None

    asyncio.run(check())


def test_cancelling_the_await_leaves_running_thread_active() -> None:
    async def check(pool: ThreadPoolExecutor) -> None:
        loop = asyncio.get_running_loop()
        started = asyncio.Event()
        release = Event()
        finished = Event()

        def work() -> None:
            loop.call_soon_threadsafe(started.set)
            if not release.wait(timeout=10):
                raise TimeoutError("The test did not release the worker")
            finished.set()

        task = asyncio.create_task(thread.run_in(pool, work))
        try:
            await asyncio.wait_for(started.wait(), timeout=5)
            task.cancel()
            with pytest.raises(asyncio.CancelledError):
                await task
            assert not finished.is_set()
        finally:
            release.set()

        assert await thread.run_in(pool, finished.is_set)

    with ThreadPoolExecutor(max_workers=1) as pool:
        asyncio.run(check(pool))
