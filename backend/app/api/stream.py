"""SSE endpoint for live scan-result streaming.

Replaces what Firestore real-time would have provided in the original v1.0 design.
See memory/architecture_decisions.md for the rationale.

Behavior:
  - On connect, subscribe to Redis pub/sub FIRST, then query Postgres for catch-up
    state. This avoids a race window where events published between the query and
    the subscribe would be lost.
  - Replay every CheckResult with seq > Last-Event-ID (set by browser EventSource
    on auto-reconnect) before forwarding live events. Events are deduplicated by
    seq so the catch-up replay and the live stream cannot double-deliver.
  - If the scan is already in a terminal status when the SSE connection opens,
    send the final scan_complete event and close immediately.
  - On terminal scan_complete, return cleanly so EventSource stops reconnecting.
"""

import asyncio
import json
import uuid
from collections.abc import AsyncIterator
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sse_starlette.sse import EventSourceResponse

from app.db.connection import get_session
from app.db.models import CheckResult, Scan
from app.streaming.pubsub import subscribe_to_scan

router = APIRouter(prefix="/api/scans", tags=["streaming"])

HEARTBEAT_INTERVAL_SECONDS = 15
TERMINAL_STATUSES = {"completed", "failed", "timeout"}


def _check_result_payload(cr: CheckResult) -> dict[str, Any]:
    return {
        "check_id": cr.check_id,
        "status": cr.status,
        "score": cr.score,
        "severity": cr.severity,
        "observed_value": cr.observed_value,
        "expected_value": cr.expected_value,
        "remediation_id": cr.remediation_id,
        "completed_at": cr.completed_at.isoformat() if cr.completed_at else None,
    }


def _scan_complete_payload(scan: Scan) -> dict[str, Any]:
    return {
        "status": scan.status,
        "overall_score": scan.overall_score,
        "grade": scan.grade,
        "category_scores": scan.category_scores,
        "completed_at": scan.completed_at.isoformat() if scan.completed_at else None,
    }


async def _scan_event_stream(
    scan_id: uuid.UUID,
    last_event_id: int,
    session: AsyncSession,
    request: Request,
) -> AsyncIterator[dict[str, Any]]:
    scan = await session.get(Scan, scan_id)
    if scan is None:
        raise HTTPException(status_code=404, detail=f"Scan {scan_id} not found")

    # Subscribe to Redis FIRST so any event arriving during catch-up is buffered.
    async with subscribe_to_scan(str(scan_id)) as live_messages:
        # Catch-up: replay every check result with seq > Last-Event-ID.
        existing = (
            await session.execute(
                select(CheckResult)
                .where(CheckResult.scan_id == scan_id, CheckResult.seq > last_event_id)
                .order_by(CheckResult.seq)
            )
        ).scalars().all()

        seen_seqs: set[int] = set()
        max_seq = last_event_id
        for cr in existing:
            seen_seqs.add(cr.seq)
            max_seq = max(max_seq, cr.seq)
            yield {
                "event": "check_complete",
                "id": str(cr.seq),
                "data": json.dumps(_check_result_payload(cr)),
            }

        # If the scan was already terminal before this connection opened,
        # send the final state and close.
        if scan.status in TERMINAL_STATUSES:
            yield {
                "event": "scan_complete",
                "id": f"final-{scan.scan_id}",
                "data": json.dumps(_scan_complete_payload(scan)),
            }
            return

        # Live: forward Redis messages until terminal.
        async for payload in live_messages:
            if await request.is_disconnected():
                return

            seq = payload.get("seq")
            if seq is not None and seq in seen_seqs:
                continue  # already replayed during catch-up
            if seq is not None:
                seen_seqs.add(seq)

            yield {
                "event": payload.get("event", "message"),
                "id": str(seq) if seq is not None else "",
                "data": json.dumps(payload.get("data", {})),
            }

            if payload.get("event") == "scan_complete":
                return


@router.get("/{scan_id}/stream")
async def stream_scan(
    scan_id: uuid.UUID,
    request: Request,
    session: AsyncSession = Depends(get_session),
) -> EventSourceResponse:
    last_event_id_header = request.headers.get("Last-Event-ID", "0")
    try:
        last_event_id = int(last_event_id_header)
    except ValueError:
        last_event_id = 0

    return EventSourceResponse(
        _scan_event_stream(scan_id, last_event_id, session, request),
        ping=HEARTBEAT_INTERVAL_SECONDS,
        headers={
            "Cache-Control": "no-cache",
            # Disables Nginx response buffering — without this, SSE events sit in
            # the proxy buffer and arrive in batches instead of as they're produced.
            "X-Accel-Buffering": "no",
        },
    )
