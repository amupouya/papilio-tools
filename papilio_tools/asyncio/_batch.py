from asyncio import Task, TaskGroup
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
    while True:
        chunk_items = islice(source, limit)
        batch = list(chunk_items)
        if not batch:
            break
        async with TaskGroup() as group:
            tasks: list[Task[T]] = []
            for item in batch:
                operation = call(item)
                task = group.create_task(operation)
                tasks.append(task)
        for task in tasks:
            yield task.result()
