"""Alert dispatcher.

Called from the scan_worker after a scan finalizes (or after the cert-expiry
cron). Iterates the destinations configured in prism.config.yaml and routes
each one to its handler.

Self-host only — the canonical hosted instance has no recipient identity to
attach alerts to (no users), so alert handlers are no-ops there.
"""

import logging
from typing import Any

import httpx

from app.config import settings
from app.scheduling.config_loader import AlertDestination, load_config

logger = logging.getLogger(__name__)

EVENT_SCORE_DROP = "score_drop"
EVENT_GRADE_DROP = "grade_drop"
EVENT_GRADE_CHANGE = "grade_change"
EVENT_CERT_EXPIRY = "cert_expiry"
EVENT_NEW_CRITICAL = "new_critical"


async def dispatch(domain: str, event: str, payload: dict[str, Any]) -> None:
    config = load_config()
    monitored = next((m for m in config.monitored_domains if m.domain == domain), None)
    if monitored is None:
        return  # not monitored on this instance

    for dest in monitored.alerts:
        if event not in dest.on:
            continue
        try:
            await _route(dest, domain, event, payload)
        except Exception:
            logger.exception("alert dispatch failed: dest=%s domain=%s event=%s",
                             dest.type, domain, event)


async def _route(
    dest: AlertDestination, domain: str, event: str, payload: dict[str, Any]
) -> None:
    if dest.type == "slack":
        await _slack(dest, domain, event, payload)
    elif dest.type == "discord":
        await _discord(dest, domain, event, payload)
    elif dest.type == "webhook":
        await _webhook(dest, domain, event, payload)
    elif dest.type == "email":
        await _email(dest, domain, event, payload)
    else:
        logger.warning("unknown alert destination type: %s", dest.type)


async def _slack(
    dest: AlertDestination, domain: str, event: str, payload: dict[str, Any]
) -> None:
    url = dest.resolve_webhook_url()
    if not url:
        logger.warning("slack alert skipped: no webhook URL")
        return
    text = _format_text(domain, event, payload)
    async with httpx.AsyncClient(timeout=10.0) as client:
        await client.post(url, json={"text": text})


async def _discord(
    dest: AlertDestination, domain: str, event: str, payload: dict[str, Any]
) -> None:
    url = dest.resolve_webhook_url()
    if not url:
        logger.warning("discord alert skipped: no webhook URL")
        return
    text = _format_text(domain, event, payload)
    async with httpx.AsyncClient(timeout=10.0) as client:
        await client.post(url, json={"content": text})


async def _webhook(
    dest: AlertDestination, domain: str, event: str, payload: dict[str, Any]
) -> None:
    url = dest.resolve_webhook_url()
    if not url:
        return
    body = {"domain": domain, "event": event, **payload}
    async with httpx.AsyncClient(timeout=10.0) as client:
        await client.post(url, json=body)


async def _email(
    dest: AlertDestination, domain: str, event: str, payload: dict[str, Any]
) -> None:
    if not settings.resend_api_key:
        logger.warning("email alert skipped: RESEND_API_KEY not configured")
        return
    if not dest.to:
        logger.warning("email alert skipped: no `to` address")
        return
    text = _format_text(domain, event, payload)
    async with httpx.AsyncClient(timeout=10.0) as client:
        await client.post(
            "https://api.resend.com/emails",
            headers={"Authorization": f"Bearer {settings.resend_api_key}"},
            json={
                "from": "Prism <prism@oriverse.world>",
                "to": [dest.to],
                "subject": f"[Prism] {event} on {domain}",
                "text": text,
            },
        )


def _format_text(domain: str, event: str, payload: dict[str, Any]) -> str:
    if event == EVENT_SCORE_DROP:
        return (
            f":warning: *{domain}* — score dropped from "
            f"{payload.get('previous_score')} to {payload.get('current_score')} "
            f"(grade {payload.get('previous_grade')} → {payload.get('current_grade')})."
        )
    if event == EVENT_GRADE_DROP or event == EVENT_GRADE_CHANGE:
        return (
            f":bell: *{domain}* — grade changed: "
            f"{payload.get('previous_grade')} → {payload.get('current_grade')} "
            f"(score {payload.get('current_score')})."
        )
    if event == EVENT_CERT_EXPIRY:
        days = payload.get("days_until_expiry")
        return f":lock: *{domain}* — TLS certificate expires in {days} day(s)."
    if event == EVENT_NEW_CRITICAL:
        return (
            f":rotating_light: *{domain}* — new critical-severity failure: "
            f"{payload.get('check_id')} ({payload.get('observed_value')})."
        )
    return f"*{domain}* — {event}: {payload}"
