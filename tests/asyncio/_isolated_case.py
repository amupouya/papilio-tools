import asyncio
import os
from pathlib import Path
from sys import argv
from time import sleep

from papilio_tools.asyncio import process


def hold(marker: Path) -> None:
    staging = marker.with_suffix(".tmp")
    staging.write_text(str(os.getpid()), encoding="utf-8")
    staging.replace(marker)
    sleep(30)


async def main(marker: Path) -> None:
    assert await process.isolated(pow, 2, 5, mod=7) == 4
    work = asyncio.create_task(process.isolated(hold, marker))
    try:
        async with asyncio.timeout(10):
            while not marker.exists():
                if work.done():
                    await work
                    raise AssertionError("The worker exited before publishing its PID")
                await asyncio.sleep(0.01)
        pid = int(marker.read_text(encoding="utf-8"))
    finally:
        work.cancel()
        try:
            await work
        except asyncio.CancelledError:
            pass

    if os.name == "posix":
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            pass
        else:
            raise AssertionError("The cancelled worker is still running")

    assert await process.isolated(os.getpid) != pid


if __name__ == "__main__":
    marker = Path(argv[1])
    asyncio.run(main(marker))
