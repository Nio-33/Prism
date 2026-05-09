"""Retention pruning.

Deletes scans (and their cascaded check_results) older than
PRISM_HISTORY_RETENTION_DAYS. Runs as a long-lived process in the same image
as the scan worker — schedule it via a separate Coolify "prism-retention"
service, or run it as a one-shot cron in your own infra.

Set PRISM_HISTORY_RETENTION_DAYS=0 to keep everything forever (the worker
exits immediately).

The Domain row is preserved even when all its scans are pruned — it's
effectively the long-lived bookmark, and re-scanning the same domain reuses it.
"""

import asyncio
import logging
import time
from datetime import datetime, timedelta, timezone

from sqlalchemy import delete, select

from app.config import settings
from app.db.connection import async_session_factory
from app.db.models import Scan

logger = logging.getLogger("prism.retention")
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")

# Once per day is plenty — retention is days-granularity.
TICK_INTERVAL_SECONDS = 24 * 3600
INITIAL_DELAY_SECONDS = 30


async def main() -> None:
    days = settings.prism_history_retention_days
    if days <= 0:
        logger.info("retention disabled (PRISM_HISTORY_RETENTION_DAYS=%s); exiting", days)
        return

    logger.info("retention worker starting; keeping %s days of scan history", days)
    while True:
        try:
            pruned = await _prune(days)
            logger.info("pruned %s scans older than %s days", pruned, days)
        except Exception:
            logger.exception("retention prune failed")
        await asyncio.sleep(TICK_INTERVAL_SECONDS)


async def _prune(retention_days: int) -> int:
    cutoff = datetime.now(timezone.utc) - timedelta(days=retention_days)
    async with async_session_factory() as session:
        # COUNT then DELETE so we can log the number. Single transaction.
        count = (
            await session.execute(
                select(Scan.scan_id).where(Scan.triggered_at < cutoff)
            )
        ).scalars().all()
        if count:
            await session.execute(delete(Scan).where(Scan.triggered_at < cutoff))
            await session.commit()
        return len(count)


if __name__ == "__main__":
    time.sleep(INITIAL_DELAY_SECONDS)
    asyncio.run(main())
