"""Scan lifecycle endpoints.

POST /api/scans          — create + enqueue
GET  /api/scans/{id}     — scan summary
GET  /api/scans/{id}/checks — every CheckResult for the scan, including raw_data
                              (drives the Evidence Grid in the UI)
"""

import uuid
from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.connection import get_session
from app.db.models import CheckResult, Domain, Scan
from app.jobs import enqueue_scan

router = APIRouter(prefix="/api/scans", tags=["scans"])


class ScanCreateRequest(BaseModel):
    domain: str = Field(min_length=1, max_length=253)


class ScanResponse(BaseModel):
    scan_id: uuid.UUID
    domain: str
    status: str
    triggered_at: datetime
    completed_at: datetime | None = None
    overall_score: int | None = None
    grade: str | None = None
    trigger_source: str

    model_config = ConfigDict(from_attributes=True)


class CheckResultResponse(BaseModel):
    check_id: str
    status: str
    score: int | None = None
    severity: str | None = None
    observed_value: str | None = None
    expected_value: str | None = None
    raw_data: dict[str, Any] | None = None
    remediation_id: str | None = None
    completed_at: datetime

    model_config = ConfigDict(from_attributes=True)


@router.post("", response_model=ScanResponse, status_code=201)
async def create_scan(
    payload: ScanCreateRequest,
    request: Request,
    session: AsyncSession = Depends(get_session),
) -> Scan:
    if await session.get(Domain, payload.domain) is None:
        session.add(Domain(domain=payload.domain))

    scan = Scan(
        domain=payload.domain,
        triggered_at=datetime.now(timezone.utc),
        trigger_source="manual",
        status="queued",
        source_ip=request.client.host if request.client else None,
    )
    session.add(scan)
    await session.commit()
    await session.refresh(scan)

    enqueue_scan(str(scan.scan_id))
    return scan


@router.get("/{scan_id}", response_model=ScanResponse)
async def get_scan(
    scan_id: uuid.UUID,
    session: AsyncSession = Depends(get_session),
) -> Scan:
    scan = await session.get(Scan, scan_id)
    if scan is None:
        raise HTTPException(status_code=404, detail=f"Scan {scan_id} not found")
    return scan


@router.get("/{scan_id}/checks", response_model=list[CheckResultResponse])
async def get_scan_checks(
    scan_id: uuid.UUID,
    session: AsyncSession = Depends(get_session),
) -> list[CheckResult]:
    """Every CheckResult for a scan, including raw_data.

    The SSE stream omits raw_data to keep messages light; this endpoint is
    what powers the Evidence Grid (and any other place that needs the
    structured details behind a check).
    """
    rows = (
        await session.execute(
            select(CheckResult)
            .where(CheckResult.scan_id == scan_id)
            .order_by(CheckResult.seq)
        )
    ).scalars().all()
    return list(rows)
