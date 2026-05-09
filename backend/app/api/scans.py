"""Scan lifecycle endpoints.

This is the minimum surface needed to drive the SSE endpoint end-to-end:
create a scan row, look it up by ID. The actual fan-out to check workers
arrives in week 2 of the build plan; until then, scans stay `queued` unless
a worker (or scripts/simulate_scan.py) advances them.
"""

import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.connection import get_session
from app.db.models import Domain, Scan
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
