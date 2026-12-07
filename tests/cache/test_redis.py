from asyncio import gather, run, sleep, timeout
from collections.abc import Callable, Iterator, Sequence
from datetime import timedelta
from os import environ
from pathlib import Path
from shutil import which
from socket import AF_UNIX, SOCK_STREAM, socket
from subprocess import STDOUT, Popen, TimeoutExpired
from time import monotonic
from time import sleep as wait
from typing import assert_type
from uuid import uuid4

import pytest

pytest.importorskip("redis")

from redis.asyncio import Redis  # noqa: E402
from redis.asyncio.retry import Retry  # noqa: E402
from redis.backoff import NoBackoff  # noqa: E402
from redis.exceptions import ConnectionError  # noqa: E402

from papilio_tools.cache.redis import MISSING, Missing, RedisCache  # noqa: E402


@pytest.fixture(scope="module")
def redis_client(
    tmp_path_factory: pytest.TempPathFactory,
) -> Iterator[Callable[[], Redis]]:
    configured_port = environ.get("PAPILIO_TEST_REDIS_PORT")
    if configured_port is not None:
        port = int(configured_port)
        yield lambda: Redis(host="127.0.0.1", port=port)
        return

    executable = which("redis-server")
    if executable is None:
        pytest.skip("Install redis-server or set PAPILIO_TEST_REDIS_PORT.")

    directory = tmp_path_factory.mktemp("papilio-redis")
    address = str(directory / "redis.sock")
    log_path = directory / "redis.log"
    command = [
        executable,
        "--port",
        "0",
        "--unixsocket",
        address,
        "--save",
        "",
        "--appendonly",
        "no",
        "--dir",
        str(directory),
    ]
    with (
        log_path.open("wb") as log,
        Popen(command, stdout=log, stderr=STDOUT) as server,
    ):
        try:
            deadline = monotonic() + 5.0
            while server.poll() is None and monotonic() < deadline:
                try:
                    with socket(AF_UNIX, SOCK_STREAM) as probe:
                        probe.connect(address)
                except OSError:
                    wait(0.01)
                else:
                    break
            else:
                pytest.fail(log_path.read_text(encoding="utf-8"))
            yield lambda: Redis(unix_socket_path=address)
        finally:
            if server.poll() is None:
                server.terminate()
                try:
                    server.wait(timeout=5)
                except TimeoutExpired:
                    server.kill()


def test_live_redis_atomic_add_and_namespace_isolation(
    redis_client: Callable[[], Redis],
) -> None:
    async def use_cache() -> None:
        namespace = uuid4().hex
        async with redis_client() as left, redis_client() as right:
            first = RedisCache(left, namespace=namespace)
            second = RedisCache(right, namespace=namespace)
            isolated = RedisCache(right, namespace=f"{namespace}:version")
            assert (
                assert_type(await first.get("version:key"), bytes | Missing) is MISSING
            )
            assert assert_type(await first.get("version:key", b"fallback"), bytes) == (
                b"fallback"
            )

            outcomes = await gather(
                first.add("version:key", b""), second.add("version:key", b"\xff\x00")
            )
            assert sum(outcomes) == 1
            winner = b"" if outcomes[0] else b"\xff\x00"
            assert await second.get("version:key") == winner
            assert await isolated.get("key") is MISSING
            await isolated.set("key", b"different")
            assert await first.get("version:key") == winner
            assert await isolated.delete("key")
            assert await first.delete("version:key")
            assert not await second.delete("version:key")

    run(use_cache())


def test_live_redis_default_ttl_and_overrides(
    redis_client: Callable[[], Redis],
) -> None:
    async def use_cache() -> None:
        namespace = uuid4().hex
        ttl = timedelta(milliseconds=60)
        async with redis_client() as client:
            cache = RedisCache(client, namespace=namespace, ttl=ttl)
            assert await cache.add("expiring", b"ttl")
            async with timeout(2):
                while await cache.get("expiring") is not MISSING:
                    await sleep(0.01)
            assert not await cache.delete("expiring")
            assert await cache.add("expiring", b"new")
            await cache.set("expiring", b"persistent", ttl=None)
            key = f"{len(namespace)}:{namespace}:expiring"
            assert await client.pttl(key) == -1

            with pytest.raises(ValueError, match="TTL"):
                await cache.add("expiring", b"invalid", ttl=timedelta(0))
            assert await cache.get("expiring") == b"persistent"
            await cache.set("expiring", b"short", ttl=timedelta(microseconds=500))
            # A positive sub-millisecond expiration is rounded up for PX.
            async with timeout(2):
                while await cache.get("expiring") is not MISSING:
                    await sleep(0.01)

    run(use_cache())


def test_redis_surfaces_connection_errors(tmp_path: Path) -> None:
    async def use_cache() -> None:
        retry = Retry(NoBackoff(), 0)
        path = str(tmp_path / "offline")
        async with Redis(unix_socket_path=path, retry=retry) as client:
            cache = RedisCache(client, namespace="test")
            with pytest.raises(ConnectionError):
                await cache.get("key")

    run(use_cache())


def test_binary_configuration_and_namespace_are_validated_at_setup() -> None:
    with pytest.raises(ValueError, match="decode_responses=False"):
        RedisCache(Redis(decode_responses=True), namespace="test")
    with pytest.raises(ValueError, match="namespace"):
        RedisCache(Redis(), namespace="")


def test_live_redis_batch_order_expiry_and_delete(
    redis_client: Callable[[], Redis],
) -> None:
    async def use_cache() -> None:
        namespace = uuid4().hex
        async with redis_client() as left, redis_client() as right:
            cache = RedisCache(left, namespace=namespace, ttl=timedelta(seconds=3))
            peer = RedisCache(right, namespace=namespace)

            await cache.set_many({"empty": b"", "second": b"data"})
            keys = ["second", "unknown", "empty", "second"]
            values = await peer.get_many(keys)
            assert assert_type(values, list[bytes | Missing]) == [
                b"data",
                MISSING,
                b"",
                b"data",
            ]
            defaults = await peer.get_many(keys, default=None)
            assert assert_type(defaults, list[bytes | None]) == [
                b"data",
                None,
                b"",
                b"data",
            ]
            key = f"{len(namespace)}:{namespace}:empty"
            assert 0 < await right.pttl(key) <= 3_000
            await cache.set_many({"empty": b""}, ttl=None)
            assert await right.pttl(key) == -1

            assert await peer.delete_many(["empty", "empty", "unknown"]) == 1
            assert await peer.get_many(["empty", "second"]) == [MISSING, b"data"]
            assert await peer.get_many([]) == []
            assert await peer.delete_many([]) == 0
            await peer.set_many({})
            assert await peer.delete_many(["second"]) == 1

    run(use_cache())


def test_live_redis_single_and_batch_decorators(
    redis_client: Callable[[], Redis],
) -> None:
    async def use_cache() -> None:
        namespace = uuid4().hex

        def key(item: int) -> str:
            return str(item)

        async with redis_client() as left, redis_client() as right:
            prices = RedisCache(left, namespace=namespace)
            peer = RedisCache(right, namespace=namespace)
            calls: list[tuple[int, ...]] = []

            @prices.cached(key=key)
            async def get_price(item: int) -> bytes:
                return str(item).encode()

            @prices.cache_many(key=key, ttl=timedelta(seconds=30))
            async def get_prices(items: Sequence[int]) -> dict[int, bytes]:
                calls.append(tuple(items))
                await peer.set("3", b"newer")
                return {item: str(item).encode() for item in reversed(items)}

            @prices.put_many(key=key)
            async def change_many() -> dict[int, bytes]:
                return {1: b"one", 2: b"two"}

            def remove_keys(items: Sequence[int]) -> tuple[str, ...]:
                return tuple(map(key, items))

            @prices.invalidate_many(keys=remove_keys)
            async def remove_many(items: Sequence[int]) -> int:
                return len(items)

            assert assert_type(await get_price(1), bytes) == b"1"
            result = assert_type(await get_prices([3, 1, 3, 2]), dict[int, bytes])
            assert list(result.items()) == [(3, b"3"), (1, b"1"), (2, b"2")]
            assert calls == [(3, 2)]
            assert await get_price(3) == b"newer"
            assert await get_price(2) == b"2"
            assert await change_many() == {1: b"one", 2: b"two"}
            assert await remove_many([1, 3]) == 2
            assert await peer.get_many(["1", "2", "3"]) == [MISSING, b"two", MISSING]

    run(use_cache())


def test_live_redis_json_codec(redis_client: Callable[[], Redis]) -> None:
    pytest.importorskip("orjson")
    pytest.importorskip("pydantic")
    from pydantic import BaseModel, ValidationError

    from papilio_tools.cache.redis.json import JsonCodec

    class Price(BaseModel):
        amount: int
        paid: bool

    async def use_cache() -> None:
        async with redis_client() as client:
            raw = RedisCache(client, namespace=uuid4().hex)
            prices = raw.with_codec(JsonCodec(Price))
            price = Price(amount=0, paid=False)
            await prices.set("price", price)
            assert await raw.get("price") == b'{"amount":0,"paid":false}'
            assert assert_type(await prices.get("price"), Price | Missing) == price
            assert await prices.get_many(["price", "missing"]) == [price, MISSING]
            await raw.set("price", b'{"amount":false}')
            with pytest.raises(ValidationError):
                await prices.get("price")

    run(use_cache())
