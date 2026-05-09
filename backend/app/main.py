from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import badges, domains, metrics, remediations, scans, stream, webhooks
from app.checks.registry import discover
from app.config import settings
from app.db.connection import engine
from app.ratelimit.middleware import IPRateLimitMiddleware


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncGenerator[None, None]:
    discover()
    yield
    await engine.dispose()


app = FastAPI(
    title="Prism API",
    version="0.0.1",
    description="Open-source continuous web posture monitoring.",
    lifespan=lifespan,
)

app.add_middleware(IPRateLimitMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.prism_frontend_url],
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

app.include_router(scans.router)
app.include_router(stream.router)
app.include_router(domains.router)
app.include_router(badges.router)
app.include_router(webhooks.router)
app.include_router(remediations.router)
app.include_router(metrics.router)


@app.get("/health", tags=["meta"])
async def health() -> dict[str, str]:
    return {"status": "ok", "env": settings.prism_env}
