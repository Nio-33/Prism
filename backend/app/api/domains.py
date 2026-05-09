"""Domain endpoints — summary + scan history."""

from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, ConfigDict
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.connection import get_session
from app.db.models import Domain, Scan

router = APIRouter(prefix="/api/domains", tags=["domains"])


class DomainSummary(BaseModel):
    domain: str
    first_scanned_at: datetime | None = None
    last_scanned_at: datetime | None = None
    latest_score: int | None = None
    latest_grade: str | None = None
    latest_category_scores: dict[str, int] | None = None

    model_config = ConfigDict(from_attributes=True)


class ScanHistoryEntry(BaseModel):
    scan_id: str
    triggered_at: datetime
    completed_at: datetime | None = None
    status: str
    trigger_source: str
    overall_score: int | None = None
    grade: str | None = None


@router.get("/{domain}", response_model=DomainSummary)
async def get_domain(
    domain: str,
    session: AsyncSession = Depends(get_session),
) -> Domain:
    row = await session.get(Domain, domain)
    if row is None:
        raise HTTPException(status_code=404, detail=f"Domain {domain} not found")
    return row


@router.get("/{domain}/scans", response_model=list[ScanHistoryEntry])
async def list_scans(
    domain: str,
    limit: int = Query(default=30, ge=1, le=200),
    session: AsyncSession = Depends(get_session),
) -> list[ScanHistoryEntry]:
    rows = (
        await session.execute(
            select(Scan)
            .where(Scan.domain == domain)
            .order_by(Scan.triggered_at.desc())
            .limit(limit)
        )
    ).scalars().all()
    return [
        ScanHistoryEntry(
            scan_id=str(s.scan_id),
            triggered_at=s.triggered_at,
            completed_at=s.completed_at,
            status=s.status,
            trigger_source=s.trigger_source,
            overall_score=s.overall_score,
            grade=s.grade,
        )
        for s in rows
    ]
