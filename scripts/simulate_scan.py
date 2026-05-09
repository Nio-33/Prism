"""Simulate a scan end-to-end without real check workers.

Drives a queued scan through the same Postgres-write + Redis-publish flow that
real workers will use, so the SSE endpoint can be tested before the check
engine is built.

Usage:
    # 1. start the stack: docker compose -f infra/docker-compose.dev.yml up -d
    # 2. run the API: cd backend && uvicorn app.main:app --reload
    # 3. create a scan: curl -X POST http://localhost:8000/api/scans \
    #      -H 'Content-Type: application/json' \
    #      -d '{"domain":"example.com"}'
    # 4. open the SSE stream in another terminal:
    #      curl -N http://localhost:8000/api/scans/<scan_id>/stream
    # 5. run this script with the scan_id to drive the simulation:
    #      python scripts/simulate_scan.py <scan_id>
"""

import asyncio
import json
import sys
import uuid
from datetime import datetime, timezone

from sqlalchemy import update

from app.db.connection import async_session_factory
from app.db.models import CheckResult, Scan
from app.streaming.pubsub import publish_scan_event

FAKE_CHECKS = [
    ("security.tls", "pass", 95, "low"),
    ("security.cert", "pass", 100, "info"),
    ("security.hsts", "fail", 0, "high"),
    ("security.csp", "warn", 60, "medium"),
    ("security.cookies", "pass", 90, "low"),
    ("infrastructure.redirects", "pass", 100, "info"),
    ("hygiene.trackers", "warn", 70, "low"),
    ("performance.lighthouse", "pass", 88, "low"),
]


async def run(scan_id: uuid.UUID) -> None:
    async with async_session_factory() as session:
        scan = await session.get(Scan, scan_id)
        if scan is None:
            print(f"scan {scan_id} not found", file=sys.stderr)
            sys.exit(1)

        await session.execute(
            update(Scan).where(Scan.scan_id == scan_id).values(status="running")
        )
        await session.commit()

        for check_id, status, score, severity in FAKE_CHECKS:
            await asyncio.sleep(0.6)  # mimic check latency
            cr = CheckResult(
                scan_id=scan_id,
                check_id=check_id,
                status=status,
                score=score,
                severity=severity,
                observed_value=f"simulated:{check_id}",
                expected_value="simulated:expected",
                raw_data={"simulated": True},
                remediation_id=f"{check_id}.generic" if status != "pass" else None,
                completed_at=datetime.now(timezone.utc),
            )
            session.add(cr)
            await session.commit()
            await session.refresh(cr)

            await publish_scan_event(
                str(scan_id),
                event="check_complete",
                seq=cr.seq,
                data={
                    "check_id": cr.check_id,
                    "status": cr.status,
                    "score": cr.score,
                    "severity": cr.severity,
                    "observed_value": cr.observed_value,
                    "expected_value": cr.expected_value,
                    "remediation_id": cr.remediation_id,
                    "completed_at": cr.completed_at.isoformat(),
                },
            )
            print(f"published seq={cr.seq} check={cr.check_id} status={cr.status}")

        # Aggregate fake final score.
        passing = sum(1 for _, status, _, _ in FAKE_CHECKS if status == "pass")
        overall = round(sum(s for _, _, s, _ in FAKE_CHECKS) / len(FAKE_CHECKS))
        grade = "B+" if overall >= 87 else "B" if overall >= 83 else "C+"

        await session.execute(
            update(Scan)
            .where(Scan.scan_id == scan_id)
            .values(
                status="completed",
                completed_at=datetime.now(timezone.utc),
                overall_score=overall,
                grade=grade,
                category_scores={
                    "security": 70,
                    "performance": 88,
                    "infrastructure": 100,
                    "hygiene": 70,
                },
            )
        )
        await session.commit()
        scan = await session.get(Scan, scan_id)

        await publish_scan_event(
            str(scan_id),
            event="scan_complete",
            data={
                "status": scan.status,
                "overall_score": scan.overall_score,
                "grade": scan.grade,
                "category_scores": scan.category_scores,
                "completed_at": scan.completed_at.isoformat(),
            },
        )
        print(f"scan complete: {passing}/{len(FAKE_CHECKS)} passing, overall={overall} grade={grade}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print(f"usage: {sys.argv[0]} <scan_id>", file=sys.stderr)
        sys.exit(2)
    asyncio.run(run(uuid.UUID(sys.argv[1])))
