"""Run synchronous Python workloads in worker processes."""

from collections.abc import AsyncGenerator, Callable, Iterable
from concurrent.futures import ProcessPoolExecutor
from contextlib import asynccontextmanager
from functools import partial
from multiprocessing import get_context
from multiprocessing.context import BaseContext
from typing import ParamSpec, TypeVar

from . import _batch, _pool

__all__ = ["imap", "isolated", "map", "pool", "run"]

A = TypeVar("A")
P = ParamSpec("P")
T = TypeVar("T")


@asynccontextmanager
async def pool(
    workers: int | None = None, *, context: BaseContext | None = None
) -> AsyncGenerator[ProcessPoolExecutor, None]:
    """Own a process pool with spawn as the default start method."""
    if context is None:
        context = get_context("spawn")
    executor = ProcessPoolExecutor(max_workers=workers, mp_context=context)
    async with _pool.managed(executor):
        yield executor


async def run(
    executor: ProcessPoolExecutor,
    function: Callable[P, T],
    /,
    *args: P.args,
    **kwargs: P.kwargs,
) -> T:
    """Run a picklable call in the supplied pool and await its result."""
    result = await _pool.run(executor, function, *args, **kwargs)
    return result


def imap(
    executor: ProcessPoolExecutor,
    function: Callable[[A], T],
    items: Iterable[A],
    /,
    *,
    limit: int,
) -> AsyncGenerator[T, None]:
    """Yield results in input order with at most limit items per window."""
    call = partial(run, executor, function)
    return _batch.ordered(call, items, limit=limit)


async def map(
    executor: ProcessPoolExecutor,
    function: Callable[[A], T],
    items: Iterable[A],
    /,
    *,
    limit: int,
) -> list[T]:
    """Run a bounded batch and collect results in input order."""
    return [result async for result in imap(executor, function, items, limit=limit)]


async def isolated(function: Callable[P, T], /, *args: P.args, **kwargs: P.kwargs) -> T:
    """Run in an AnyIO worker that terminates if its running call is cancelled."""
    try:
        from anyio import to_process
    except ModuleNotFoundError as error:
        if error.name != "anyio":
            raise
        raise ModuleNotFoundError(
            "Install papilio-tools[process] to use process.isolated", name="anyio"
        ) from error

    call = partial(function, *args, **kwargs)
    result = await to_process.run_sync(call, cancellable=True)
    return result
