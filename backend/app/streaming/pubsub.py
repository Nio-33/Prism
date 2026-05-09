"""Redis pub/sub helpers for live scan streaming.

The flow:
  - Workers call `publish_scan_event(scan_id, event, data, seq)` after writing
    each CheckResult row to Postgres.
  - The SSE handler calls `subscribe_to_scan(scan_id)` to receive those events
    and forward them to the browser.
"""

import contextlib
import json
from collections.abc import AsyncIterator
from typing import Any

import redis.asyncio as aioredis

from app.config import settings


def channel_for_scan(scan_id: str) -> str:
    return f"scan:{scan_id}"


async def publish_scan_event(
    scan_id: str,
    event: str,
    data: dict[str, Any],
    seq: int | None = None,
) -> None:
    """Publish a scan event. Called by workers after a check completes."""
    client: aioredis.Redis = aioredis.from_url(settings.redis_url)
    try:
        payload = json.dumps({"event": event, "seq": seq, "data": data})
        await client.publish(channel_for_scan(scan_id), payload)
    finally:
        await client.aclose()


@contextlib.asynccontextmanager
async def subscribe_to_scan(scan_id: str) -> AsyncIterator[AsyncIterator[dict[str, Any]]]:
    """Subscribe to a scan's pub/sub channel.

    Yields an async iterator of decoded JSON payloads. The subscription is set
    up before the iterator is yielded, so the caller can safely query Postgres
    for catch-up state after entering the context — events arriving during the
    catch-up read are buffered by Redis and delivered when the caller starts
    iterating.
    """
    client: aioredis.Redis = aioredis.from_url(settings.redis_url)
    pubsub = client.pubsub()
    channel = channel_for_scan(scan_id)
    try:
        await pubsub.subscribe(channel)

        async def _iter() -> AsyncIterator[dict[str, Any]]:
            async for raw in pubsub.listen():
                if raw.get("type") != "message":
                    continue
                data = raw.get("data")
                if isinstance(data, bytes):
                    data = data.decode("utf-8")
                try:
                    yield json.loads(data)
                except (TypeError, json.JSONDecodeError):
                    continue

        yield _iter()
    finally:
        with contextlib.suppress(Exception):
            await pubsub.unsubscribe(channel)
        with contextlib.suppress(Exception):
            await pubsub.aclose()
        await client.aclose()
