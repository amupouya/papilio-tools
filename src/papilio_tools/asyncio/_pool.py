from asyncio import get_running_loop, to_thread
from collections.abc import AsyncGenerator, Callable
from concurrent.futures import Executor
from contextlib import asynccontextmanager
from functools import partial
from typing import ParamSpec, TypeVar

P = ParamSpec("P")
T = TypeVar("T")
E = TypeVar("E", bound=Executor)


async def run(
    pool: Executor, function: Callable[P, T], /, *args: P.args, **kwargs: P.kwargs
) -> T:
    """Run a synchronous callable in a caller-owned executor.

    Cancelling the await can leave a running callable active in the worker.
    """
    loop = get_running_loop()
    call = partial(function, *args, **kwargs)
    result = await loop.run_in_executor(pool, call)
    return result


@asynccontextmanager
async def managed(pool: E) -> AsyncGenerator[E, None]:
    try:
        yield pool
    finally:
        await to_thread(pool.shutdown, cancel_futures=True)
