"""Webhook handler for deploy hooks (Vercel/Netlify/custom).

Triggers an immediate scan when a deploy completes. If `PRISM_WEBHOOK_SECRET`
is configured, the request must include a matching `secret` field in the body
or `X-Prism-Secret` header. Otherwise the webhook is open (default for the
hosted instance, IP-rate-limited).
"""

import hmac
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Header, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.db.connection import get_session
from app.db.models import Domain, Scan
from app.jobs import enqueue_scan

router = APIRouter(prefix="/api/webhooks", tags=["webhooks"])


class DeployWebhook(BaseModel):
    domain: str = Field(min_length=1, max_length=253)
    commit_sha: str | None = None
    secret: str | None = None


class DeployWebhookResponse(BaseModel):
    scan_id: str
    status: str = "queued"


@router.post("/deploy", response_model=DeployWebhookResponse, status_code=202)
async def deploy(
    payload: DeployWebhook,
    request: Request,
    x_prism_secret: str | None = Header(default=None),
    session: AsyncSession = Depends(get_session),
) -> DeployWebhookResponse:
    expected = settings.prism_webhook_secret
    if expected:
        provided = payload.secret or x_prism_secret
        if not provided or not hmac.compare_digest(provided, expected):
            raise HTTPException(status_code=401, detail="invalid webhook secret")

    if await session.get(Domain, payload.domain) is None:
        session.add(Domain(domain=payload.domain))

    scan = Scan(
        domain=payload.domain,
        triggered_at=datetime.now(timezone.utc),
        trigger_source="webhook",
        status="queued",
        source_ip=request.client.host if request.client else None,
    )
    session.add(scan)
    await session.commit()
    await session.refresh(scan)

    enqueue_scan(str(scan.scan_id))
    return DeployWebhookResponse(scan_id=str(scan.scan_id))
