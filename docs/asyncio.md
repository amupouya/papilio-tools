# Asyncio workers

Import `thread` and `process` from `papilio_tools.asyncio`. Use a thread
for synchronous I/O and a process for CPU-heavy Python code. Both modules
forward arguments and preserve the return type of the scheduled function.

## Threads

Use `thread.run(fn, ...)` to run a synchronous call in asyncio's default
thread pool. For dedicated capacity, use `thread.pool(workers)` with
`thread.run_in(pool, fn, ...)`. Both propagate the caller's context
variables to the worker.

```python
from papilio_tools.asyncio import thread

data = await thread.run(path.read_text, encoding="utf-8")

async with thread.pool(4) as io:
    contents = await thread.map(read_text, paths, limit=8, executor=io)
```

## Processes

Run several calls through one process pool. The pool uses the spawn start
method by default. Supply `context=` to choose another native
multiprocessing context, or pass an existing `ProcessPoolExecutor` to
`process.run`, `process.map`, or `process.imap`. A process callable must
be importable and its arguments and results must be picklable.

Save this example as `report.py` and run `python report.py`. It prints
`333283335000` followed by `[5, 14]`.

```python
import asyncio

from papilio_tools.asyncio import process


def sum_squares(count: int) -> int:
    return sum(value * value for value in range(count))


async def main() -> None:
    async with process.pool(2) as cpu:
        total = await process.run(cpu, sum_squares, 10_000)
        totals = await process.map(cpu, sum_squares, [3, 4], limit=2)
    print(total)
    print(totals)


if __name__ == "__main__":
    asyncio.run(main())
```

### Stop a running process on cancellation

Install the optional process integration.

```sh
python -m pip install 'papilio-tools[process]'
```

`process.isolated(fn, ...)` uses an AnyIO worker process. Cancelling an
active call terminates its worker. For a deadline, wrap the await in
`asyncio.timeout(seconds)`. Termination is abrupt, so use this mode for
work that can be interrupted at any point.

## Batches and shutdown

- Both modules offer `map` for a list of results and `imap` for an async
  stream. Pass a synchronous iterable and a positive `limit`. The limit
  controls how many items the batch takes and schedules per window. Results
  follow input order and each window completes before yielding. Batch worker
  failures surface as an `ExceptionGroup`.
- Use `contextlib.aclosing` when you may exit a stream early. Close the stream
  while the pool is still open.
- The `pool` context managers cancel pending work on exit when the native
  executor permits it. They wait for running work and shut down outside the
  event loop thread. The application owns the lifetime of an executor it
  passes in.
- Cancelling an await on a regular thread or process pool can leave already
  running work active. Set a deadline in the underlying operation where it
  supports one.
