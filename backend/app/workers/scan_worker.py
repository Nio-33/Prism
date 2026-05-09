"""Scan parent-job worker.

Picks up a queued scan, fans out registered checks, persists each result,
publishes SSE events as results land, then aggregates and finalizes.

Two execution modes for checks:
  - inline: scan_worker awaits run() via asyncio.gather
  - dispatched: scan_worker enqueues to a dedicated RQ queue (e.g. Lighthouse
    on the Chromium-equipped worker) and polls Postgres for the result row
    before aggregating.

The polling is bounded by `dispatch_queue_timeout_seconds` per check; if a
queued check doesn't finish in time the scan finalizes without it.
"""

import asyncio
import logging
import uuid
from collections.abc import Iterable
from datetime import datetime, timezone

from sqlalchemy import func, select, update

from app.alerts import dispatcher as alerts
from app.checks.base import BaseCheck, CheckResult, ScanTarget, Severity, Status
from app.checks.registry import all_checks, discover
from app.checks.runner import run_check
from app.db.connection import async_session_factory
from app.db.models import CheckResult as CheckResultModel
from app.db.models import Domain, Scan
from app.jobs import enqueue_lighthouse
from app.scoring.aggregator import compute_scores
from app.scoring.grader import score_to_grade
from app.scheduling.config_loader import load_config
from app.streaming.pubsub import publish_scan_event

logger = logging.getLogger(__name__)

DISPATCH_POLL_INTERVAL_SECONDS = 1.5
DISPATCH_POLL_TIMEOUT_SECONDS = 150


def execute_scan(scan_id: str) -> None:
    """RQ entrypoint."""
    asyncio.run(_execute_scan_async(uuid.UUID(scan_id)))


async def _execute_scan_async(scan_id: uuid.UUID) -> None:
    discover()

    target = await _mark_running(scan_id)
    if target is None:
        return

    inline_checks, dispatched_checks = _split_by_dispatch(all_checks())
    _enqueue_dispatched(scan_id, target, dispatched_checks)

    inline_task = asyncio.gather(
        *(_run_persist_publish(scan_id, c, target) for c in inline_checks)
    )
    poll_tasks = [
        _wait_for_dispatched_result(scan_id, c) for c in dispatched_checks
    ]

    inline_results = await inline_task
    dispatched_results = await asyncio.gather(*poll_tasks) if poll_tasks else []

    results: list[CheckResult] = list(inline_results) + [
        r for r in dispatched_results if r is not None
    ]
    await _finalize(scan_id, results)


def _split_by_dispatch(
    checks: Iterable[BaseCheck],
) -> tuple[list[BaseCheck], list[BaseCheck]]:
    inline: list[BaseCheck] = []
    dispatched: list[BaseCheck] = []
    for c in checks:
        (dispatched if c.dispatch_queue else inline).append(c)
    return inline, dispatched


def _enqueue_dispatched(
    scan_id: uuid.UUID, target: ScanTarget, checks: list[BaseCheck]
) -> None:
    for c in checks:
        if c.id == "performance.lighthouse":
            enqueue_lighthouse(str(scan_id), target.url)
        else:
            logger.warning("no dispatcher wired for check %s", c.id)


async def _wait_for_dispatched_result(
    scan_id: uuid.UUID, check: BaseCheck
) -> CheckResult | None:
    """Poll Postgres until the dispatched worker has written a CheckResult row."""
    deadline = asyncio.get_event_loop().time() + DISPATCH_POLL_TIMEOUT_SECONDS
    while asyncio.get_event_loop().time() < deadline:
        async with async_session_factory() as session:
            row = (
                await session.execute(
                    select(CheckResultModel).where(
                        CheckResultModel.scan_id == scan_id,
                        CheckResultModel.check_id == check.id,
                    )
                )
            ).scalar_one_or_none()
            if row is not None:
                return CheckResult(
                    check_id=row.check_id,
                    status=Status(row.status),
                    score=row.score or 0,
                    severity=Severity(row.severity) if row.severity else Severity.LOW,
                    observed_value=row.observed_value,
                    expected_value=row.expected_value,
                    raw_data=row.raw_data or {},
                    remediation_id=row.remediation_id,
                )
        await asyncio.sleep(DISPATCH_POLL_INTERVAL_SECONDS)

    logger.warning(
        "dispatched check %s did not complete within %ss",
        check.id,
        DISPATCH_POLL_TIMEOUT_SECONDS,
    )
    return None


async def _mark_running(scan_id: uuid.UUID) -> ScanTarget | None:
    async with async_session_factory() as session:
        scan = await session.get(Scan, scan_id)
        if scan is None:
            logger.warning("scan %s not found", scan_id)
            return None

        await session.execute(
            update(Scan).where(Scan.scan_id == scan_id).values(status="running")
        )
        await session.commit()

        return ScanTarget(url=_url_for(scan.domain))


async def _run_persist_publish(
    scan_id: uuid.UUID, check: BaseCheck, target: ScanTarget
) -> CheckResult:
    result = await run_check(check, target)

    async with async_session_factory() as session:
        cr = CheckResultModel(
            scan_id=scan_id,
            check_id=result.check_id,
            status=result.status.value,
            score=result.score,
            severity=result.severity.value,
            observed_value=result.observed_value,
            expected_value=result.expected_value,
            raw_data=result.raw_data,
            remediation_id=result.remediation_id,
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

    return result


async def _finalize(scan_id: uuid.UUID, results: list[CheckResult]) -> None:
    overall, category_scores = compute_scores(results)
    grade = score_to_grade(overall)
    completed_at = datetime.now(timezone.utc)

    async with async_session_factory() as session:
        await session.execute(
            update(Scan)
            .where(Scan.scan_id == scan_id)
            .values(
                status="completed",
                completed_at=completed_at,
                overall_score=overall,
                grade=grade,
                category_scores=category_scores,
            )
        )

        scan = await session.get(Scan, scan_id)
        domain_row = await session.get(Domain, scan.domain)
        previous_score = domain_row.latest_score if domain_row else None
        previous_grade = domain_row.latest_grade if domain_row else None

        await session.execute(
            update(Domain)
            .where(Domain.domain == scan.domain)
            .values(
                first_scanned_at=func.coalesce(Domain.first_scanned_at, completed_at),
                last_scanned_at=completed_at,
                latest_scan_id=scan_id,
                latest_score=overall,
                latest_grade=grade,
                latest_category_scores=category_scores,
            )
        )
        await session.commit()

    await publish_scan_event(
        str(scan_id),
        event="scan_complete",
        data={
            "status": "completed",
            "overall_score": overall,
            "grade": grade,
            "category_scores": category_scores,
            "completed_at": completed_at.isoformat(),
        },
    )

    await _maybe_alert(scan.domain, overall, grade, previous_score, previous_grade, results)


async def _maybe_alert(
    domain: str,
    overall: int,
    grade: str,
    previous_score: int | None,
    previous_grade: str | None,
    results: list[CheckResult],
) -> None:
    """Self-host only — fire alerts based on prism.config.yaml destinations."""
    config = load_config()
    if not any(m.domain == domain for m in config.monitored_domains):
        return  # not monitored — no alerts to fire

    if previous_score is not None:
        delta = previous_score - overall
        if delta >= config.alerts.score_drop_threshold:
            await alerts.dispatch(
                domain,
                alerts.EVENT_SCORE_DROP,
                {
                    "previous_score": previous_score,
                    "current_score": overall,
                    "previous_grade": previous_grade,
                    "current_grade": grade,
                },
            )
        if previous_grade and previous_grade != grade:
            await alerts.dispatch(
                domain,
                alerts.EVENT_GRADE_CHANGE,
                {
                    "previous_grade": previous_grade,
                    "current_grade": grade,
                    "current_score": overall,
                },
            )

    for r in results:
        if r.status in (Status.FAIL, Status.ERROR) and r.severity == Severity.CRITICAL:
            await alerts.dispatch(
                domain,
                alerts.EVENT_NEW_CRITICAL,
                {
                    "check_id": r.check_id,
                    "observed_value": r.observed_value,
                    "score": r.score,
                },
            )


def _url_for(domain: str) -> str:
    if domain.startswith(("http://", "https://")):
        return domain
    return f"https://{domain}"
