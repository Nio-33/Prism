"""Prometheus-compatible metrics endpoint.

Exposes a small set of counters and gauges scraped by the operator's
Prometheus / Grafana setup. v1 metrics are deliberately minimal — scan throughput,
queue depth, and check error rate are what you need on day one.
"""

from fastapi import APIRouter, Depends, Response
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.connection import get_session
from app.db.models import CheckResult, Scan
from app.jobs import default_queue, lighthouse_queue

router = APIRouter(tags=["meta"])


@router.get("/metrics")
async def metrics(session: AsyncSession = Depends(get_session)) -> Response:
    scan_counts = (
        await session.execute(
            select(Scan.status, func.count(Scan.scan_id)).group_by(Scan.status)
        )
    ).all()
    error_count = (
        await session.execute(
            select(func.count(CheckResult.check_result_id)).where(
                CheckResult.status == "error"
            )
        )
    ).scalar_one()
    pass_count = (
        await session.execute(
            select(func.count(CheckResult.check_result_id)).where(
                CheckResult.status == "pass"
            )
        )
    ).scalar_one()

    lines = [
        "# HELP prism_scans_total Number of scans by terminal status.",
        "# TYPE prism_scans_total counter",
    ]
    for status, count in scan_counts:
        lines.append(f'prism_scans_total{{status="{status}"}} {count}')

    lines += [
        "# HELP prism_check_results_total Number of check results by status.",
        "# TYPE prism_check_results_total counter",
        f'prism_check_results_total{{status="error"}} {error_count}',
        f'prism_check_results_total{{status="pass"}} {pass_count}',
        "# HELP prism_queue_depth Current RQ queue depth.",
        "# TYPE prism_queue_depth gauge",
        f'prism_queue_depth{{queue="default"}} {len(default_queue)}',
        f'prism_queue_depth{{queue="lighthouse"}} {len(lighthouse_queue)}',
    ]

    body = "\n".join(lines) + "\n"
    return Response(content=body, media_type="text/plain; version=0.0.4")
