"""Cert-expiry monitor.

Cert expiry is the most common high-impact production incident in the security
category — and the one most easily prevented with an alert that fires N days
before. Per-scan alerts only fire when a scan happens to run; if nobody is
scanning, the cert expires silently. This monitor checks every monitored
domain daily independent of the scan schedule.

Self-host only. Reads `monitored_domains` from prism.config.yaml. Fires
EVENT_CERT_EXPIRY through the alert dispatcher when the latest cert check
shows N days remaining where N is in `alerts.cert_expiry_days`.

Run as a separate long-lived service (similar pattern to the scheduler).
"""

import asyncio
import logging
import time

from sqlalchemy import select

from app.alerts import dispatcher as alerts
from app.db.connection import async_session_factory
from app.db.models import CheckResult, Scan
from app.scheduling.config_loader import load_config

logger = logging.getLogger("prism.cert_expiry")
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")

TICK_INTERVAL_SECONDS = 6 * 3600  # every 6h
INITIAL_DELAY_SECONDS = 30
CERT_CHECK_ID = "security.cert"


async def main() -> None:
    logger.info("cert-expiry monitor starting; tick every %ss", TICK_INTERVAL_SECONDS)
    while True:
        try:
            await _tick()
        except Exception:
            logger.exception("cert-expiry tick failed")
        await asyncio.sleep(TICK_INTERVAL_SECONDS)


async def _tick() -> None:
    config = load_config()
    if not config.monitored_domains:
        return

    thresholds = sorted(set(config.alerts.cert_expiry_days), reverse=True)
    for monitored in config.monitored_domains:
        days_left = await _latest_days_remaining(monitored.domain)
        if days_left is None:
            continue
        # Fire only if we're within ~1 day of a threshold — avoids spamming
        # every time the monitor wakes up while still inside the window.
        for t in thresholds:
            if t - 1 <= days_left <= t:
                await alerts.dispatch(
                    monitored.domain,
                    alerts.EVENT_CERT_EXPIRY,
                    {"days_until_expiry": days_left, "threshold": t},
                )
                break


async def _latest_days_remaining(domain: str) -> int | None:
    """Pull the most recent security.cert CheckResult and read its days-left."""
    async with async_session_factory() as session:
        latest_scan = (
            await session.execute(
                select(Scan.scan_id)
                .where(Scan.domain == domain, Scan.status == "completed")
                .order_by(Scan.triggered_at.desc())
                .limit(1)
            )
        ).scalar_one_or_none()
        if latest_scan is None:
            return None

        cert = (
            await session.execute(
                select(CheckResult).where(
                    CheckResult.scan_id == latest_scan,
                    CheckResult.check_id == CERT_CHECK_ID,
                )
            )
        ).scalar_one_or_none()

    if cert is None or not cert.observed_value:
        return None

    # The cert check writes "valid, N days remaining" or "expires in N days"
    # in observed_value. Parse the number out — it's a stable contract since
    # we own both sides.
    import re

    match = re.search(r"(\d+)\s+days", cert.observed_value)
    return int(match.group(1)) if match else None


if __name__ == "__main__":
    time.sleep(INITIAL_DELAY_SECONDS)
    asyncio.run(main())
