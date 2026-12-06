from asyncio import TaskGroup
from collections.abc import AsyncGenerator, Callable, Coroutine, Iterable
from itertools import islice
from typing import TypeVar

A = TypeVar("A")
T = TypeVar("T")


async def ordered(
    call: Callable[[A], Coroutine[object, object, T]],
    items: Iterable[A],
    *,
    limit: int,
) -> AsyncGenerator[T, None]:
    if limit < 1:
        raise ValueError("limit must be at least one")

    source = iter(items)
    while batch := list(islice(source, limit)):
        async with TaskGroup() as group:
            tasks = [group.create_task(call(item)) for item in batch]
        for task in tasks:
            yield task.result()
