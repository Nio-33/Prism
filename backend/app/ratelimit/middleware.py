"""IP-based sliding-window rate limiter.

Applied to mutation endpoints (`POST /api/scans`, `POST /api/webhooks/deploy`).
Backed by Redis sorted-sets keyed by source IP.

We DO NOT rate-limit reads (scan results, badges, history) because those are
the marketing surface — a popular scan being viewed by 100 users shouldn't
trigger 429s for any of them. Read-side abuse, if it ever materializes, is
addressed via CDN edge caching.

Per-domain rate limiting (one scan per domain per N seconds, regardless of
source IP) is enforced separately on the create-scan path to prevent the
hosted instance being used as a DDoS reflector.

Set `PRISM_RATE_LIMIT_PER_HOUR=0` to disable IP limiting (typical for self-host).
"""

import time
from typing import Awaitable, Callable

import redis.asyncio as aioredis
from fastapi import Request
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.types import ASGIApp

from app.config import settings

WINDOW_SECONDS = 3600
RATE_LIMITED_PATHS = {
    ("POST", "/api/scans"),
    ("POST", "/api/webhooks/deploy"),
}


class IPRateLimitMiddleware(BaseHTTPMiddleware):
    def __init__(self, app: ASGIApp) -> None:
        super().__init__(app)
        self._redis: aioredis.Redis | None = None

    async def dispatch(
        self,
        request: Request,
        call_next: Callable[[Request], Awaitable],
    ):
        limit = settings.prism_rate_limit_per_hour
        if limit <= 0:
            return await call_next(request)

        if (request.method, request.url.path) not in RATE_LIMITED_PATHS:
            return await call_next(request)

        ip = _client_ip(request)
        client = await self._get_redis()
        allowed, count = await _check_and_record(client, ip, limit)

        if not allowed:
            return JSONResponse(
                status_code=429,
                content={
                    "error": "rate_limit_exceeded",
                    "limit_per_hour": limit,
                    "current_count": count,
                    "retry_after_seconds": WINDOW_SECONDS,
                },
                headers={"Retry-After": str(WINDOW_SECONDS)},
            )

        return await call_next(request)

    async def _get_redis(self) -> aioredis.Redis:
        if self._redis is None:
            self._redis = aioredis.from_url(settings.redis_url)
        return self._redis


async def _check_and_record(
    client: aioredis.Redis, ip: str, limit: int
) -> tuple[bool, int]:
    """Sliding-window via sorted set: drop entries older than now-3600, add now, count."""
    now = time.time()
    cutoff = now - WINDOW_SECONDS
    key = f"rl:ip:{ip}"

    pipe = client.pipeline()
    pipe.zremrangebyscore(key, 0, cutoff)
    pipe.zcard(key)
    _, count_before = await pipe.execute()

    if count_before >= limit:
        return False, count_before

    pipe = client.pipeline()
    pipe.zadd(key, {str(now): now})
    pipe.expire(key, WINDOW_SECONDS)
    await pipe.execute()
    return True, count_before + 1


def _client_ip(request: Request) -> str:
    # Trust X-Forwarded-For when behind a proxy. Coolify/Vercel set this.
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"
