"""Run synchronous I/O and other blocking work in threads."""

from asyncio import to_thread as run
from collections.abc import AsyncGenerator, Callable, Iterable
from concurrent.futures import ThreadPoolExecutor
from contextlib import asynccontextmanager
from contextvars import copy_context
from functools import partial
from typing import ParamSpec, TypeVar

from . import _batch, _pool

__all__ = ["imap", "map", "pool", "run", "run_in"]

A = TypeVar("A")
P = ParamSpec("P")
T = TypeVar("T")


@asynccontextmanager
async def pool(
    workers: int | None = None, *, name: str = ""
) -> AsyncGenerator[ThreadPoolExecutor, None]:
    """Own a dedicated thread pool and close it outside the event loop."""
    executor = ThreadPoolExecutor(max_workers=workers, thread_name_prefix=name)
    async with _pool.managed(executor):
        yield executor


async def run_in(
    executor: ThreadPoolExecutor,
    function: Callable[P, T],
    /,
    *args: P.args,
    **kwargs: P.kwargs,
) -> T:
    """Run in the supplied thread pool with the caller's context variables."""
    context = copy_context()
    result = await _pool.run(executor, context.run, function, *args, **kwargs)
    return result


def imap(
    function: Callable[[A], T],
    items: Iterable[A],
    /,
    *,
    limit: int,
    executor: ThreadPoolExecutor | None = None,
) -> AsyncGenerator[T, None]:
    """Yield results in input order with at most limit items per window."""
    call = (
        partial(run, function)
        if executor is None
        else partial(run_in, executor, function)
    )
    return _batch.ordered(call, items, limit=limit)


async def map(
    function: Callable[[A], T],
    items: Iterable[A],
    /,
    *,
    limit: int,
    executor: ThreadPoolExecutor | None = None,
) -> list[T]:
    """Run a bounded batch and collect results in input order."""
    return [
        result async for result in imap(function, items, limit=limit, executor=executor)
    ]
