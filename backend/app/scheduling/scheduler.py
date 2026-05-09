"""Self-host scheduler.

Runs as a separate long-lived process. Every minute:
  - Re-reads prism.config.yaml.
  - For each monitored domain, computes next run time from its cron schedule.
  - Enqueues a scan if the next run time has passed.
  - Stores the last-run timestamp in Redis so the schedule survives restarts.

Run as: `python -m app.scheduling.scheduler`
Or via Coolify as a separate "prism-scheduler" service.

This is a no-op on the canonical hosted instance (no monitored_domains in
config) — scheduled scans only happen on self-hosted instances.
"""

import asyncio
import logging
import time
from datetime import datetime, timezone

import redis.asyncio as aioredis
from croniter import croniter

from app.config import settings
from app.db.connection import async_session_factory
from app.db.models import Domain, Scan
from app.jobs import enqueue_scan
from app.scheduling.config_loader import load_config

logger = logging.getLogger("prism.scheduler")
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")

POLL_INTERVAL_SECONDS = 60
NEXT_RUN_KEY = "prism:scheduler:next_run"


async def main() -> None:
    redis = aioredis.from_url(settings.redis_url)
    logger.info("scheduler starting; poll interval %ss", POLL_INTERVAL_SECONDS)
    try:
        while True:
            await _tick(redis)
            await asyncio.sleep(POLL_INTERVAL_SECONDS)
    finally:
        await redis.aclose()


async def _tick(redis: aioredis.Redis) -> None:
    config = load_config()
    if not config.monitored_domains:
        return

    now = datetime.now(timezone.utc)
    for monitored in config.monitored_domains:
        next_run_raw = await redis.hget(NEXT_RUN_KEY, monitored.domain)
        if next_run_raw is None:
            # First time — initialize the schedule from now.
            next_dt = croniter(monitored.schedule, now).get_next(datetime)
            await redis.hset(NEXT_RUN_KEY, monitored.domain, next_dt.timestamp())
            logger.info("initialized schedule for %s; next=%s", monitored.domain, next_dt)
            continue

        next_dt = datetime.fromtimestamp(float(next_run_raw), tz=timezone.utc)
        if now < next_dt:
            continue

        try:
            await _trigger_scan(monitored.domain)
        except Exception:
            logger.exception("failed to trigger scan for %s", monitored.domain)
            continue

        bumped = croniter(monitored.schedule, now).get_next(datetime)
        await redis.hset(NEXT_RUN_KEY, monitored.domain, bumped.timestamp())
        logger.info("triggered scan for %s; next=%s", monitored.domain, bumped)


async def _trigger_scan(domain: str) -> None:
    async with async_session_factory() as session:
        if await session.get(Domain, domain) is None:
            session.add(Domain(domain=domain))
        scan = Scan(
            domain=domain,
            triggered_at=datetime.now(timezone.utc),
            trigger_source="scheduled",
            status="queued",
        )
        session.add(scan)
        await session.commit()
        await session.refresh(scan)
        scan_id = str(scan.scan_id)

    enqueue_scan(scan_id)


if __name__ == "__main__":
    # Wait briefly for postgres + redis on first boot.
    time.sleep(3)
    asyncio.run(main())
