"""Lighthouse worker.

Runs the Lighthouse CLI as a subprocess against the target URL, parses the
JSON output, and persists a CheckResult + publishes an SSE event using the
same pattern as inline checks.

The Chromium binary and the `lighthouse` CLI are installed in
Dockerfile.lighthouse — this worker only runs in containers built from that
image.
"""

import asyncio
import json
import logging
import uuid
from datetime import datetime, timezone
from typing import Any

from app.db.connection import async_session_factory
from app.db.models import CheckResult as CheckResultModel
from app.streaming.pubsub import publish_scan_event

logger = logging.getLogger(__name__)

CHECK_ID = "performance.lighthouse"
SUBPROCESS_TIMEOUT_SECONDS = 110  # hard cap below the BaseCheck timeout


def execute_lighthouse(scan_id: str, url: str) -> None:
    """RQ entrypoint."""
    asyncio.run(_run_async(uuid.UUID(scan_id), url))


async def _run_async(scan_id: uuid.UUID, url: str) -> None:
    payload = await _run_lighthouse(url)

    async with async_session_factory() as session:
        cr = CheckResultModel(
            scan_id=scan_id,
            check_id=CHECK_ID,
            status=payload["status"],
            score=payload["score"],
            severity=payload["severity"],
            observed_value=payload["observed_value"],
            expected_value=payload["expected_value"],
            raw_data=payload["raw_data"],
            remediation_id=payload.get("remediation_id"),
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


async def _run_lighthouse(url: str) -> dict[str, Any]:
    cmd = [
        "lighthouse",
        url,
        "--output=json",
        "--quiet",
        "--no-enable-error-reporting",
        "--chrome-flags=--headless=new --no-sandbox --disable-gpu --disable-dev-shm-usage",
    ]
    try:
        proc = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
    except FileNotFoundError:
        return _error_payload("lighthouse CLI not found in container")

    try:
        stdout, stderr = await asyncio.wait_for(
            proc.communicate(), timeout=SUBPROCESS_TIMEOUT_SECONDS
        )
    except asyncio.TimeoutError:
        proc.kill()
        await proc.wait()
        return _error_payload(f"lighthouse timed out after {SUBPROCESS_TIMEOUT_SECONDS}s")

    if proc.returncode != 0:
        msg = (stderr or b"").decode("utf-8", errors="replace")[:400]
        return _error_payload(f"lighthouse exited {proc.returncode}: {msg}")

    try:
        report = json.loads(stdout)
    except json.JSONDecodeError as e:
        return _error_payload(f"could not parse lighthouse JSON: {e}")

    return _parse_report(report)


def _parse_report(report: dict[str, Any]) -> dict[str, Any]:
    categories = report.get("categories") or {}

    def _score(cat: str) -> int | None:
        s = categories.get(cat, {}).get("score")
        return None if s is None else round(100 * s)

    perf = _score("performance")
    acc = _score("accessibility")
    bp = _score("best-practices")
    seo = _score("seo")

    audits = report.get("audits") or {}
    lcp = audits.get("largest-contentful-paint", {}).get("numericValue")
    cls = audits.get("cumulative-layout-shift", {}).get("numericValue")
    inp = audits.get("interaction-to-next-paint", {}).get("numericValue")
    fcp = audits.get("first-contentful-paint", {}).get("numericValue")
    tbt = audits.get("total-blocking-time", {}).get("numericValue")

    sub_scores = [s for s in (perf, acc, bp, seo) if s is not None]
    avg = round(sum(sub_scores) / len(sub_scores)) if sub_scores else 0

    if avg >= 90:
        status = "pass"
        severity = "info"
    elif avg >= 75:
        status = "warn"
        severity = "low"
    else:
        status = "fail"
        severity = "low"

    return {
        "status": status,
        "score": avg,
        "severity": severity,
        "observed_value": (
            f"perf={perf} acc={acc} best-practices={bp} seo={seo}"
        ),
        "expected_value": "all >= 90",
        "raw_data": {
            "performance": perf,
            "accessibility": acc,
            "best_practices": bp,
            "seo": seo,
            "lcp_ms": lcp,
            "cls": cls,
            "inp_ms": inp,
            "fcp_ms": fcp,
            "tbt_ms": tbt,
        },
        "remediation_id": None if avg >= 90 else f"{CHECK_ID}.improve",
    }


def _error_payload(msg: str) -> dict[str, Any]:
    logger.warning("lighthouse run failed: %s", msg)
    return {
        "status": "error",
        "score": 0,
        "severity": "low",
        "observed_value": msg,
        "expected_value": None,
        "raw_data": {"error": msg},
        "remediation_id": None,
    }
