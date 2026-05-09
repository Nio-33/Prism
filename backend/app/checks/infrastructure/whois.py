"""infrastructure.whois — domain registration data.

Pure-Python WHOIS lookup over port 43. The check is informational — the
score is always 100 when the lookup succeeds, ERROR when it fails (e.g.
network blocks port 43, or the TLD's WHOIS server is unreachable).
"""

import asyncio
from datetime import datetime
from typing import Any

import whois  # python-whois

from app.checks.base import BaseCheck, Category, CheckResult, ScanTarget, Severity, Status
from app.checks.registry import register


class WhoisCheck(BaseCheck):
    id = "infrastructure.whois"
    category = Category.INFRASTRUCTURE
    name = "WHOIS / Registration"
    description = "Looks up the WHOIS record for the domain — registrar, dates, name servers."
    severity_when_failed = Severity.LOW
    weight = 0.05
    timeout_seconds = 12

    async def run(self, target: ScanTarget) -> CheckResult:
        host = target.hostname
        if not host:
            return CheckResult(
                check_id=self.id,
                status=Status.ERROR,
                score=0,
                severity=Severity.LOW,
                observed_value="no hostname",
            )

        loop = asyncio.get_event_loop()
        try:
            record = await loop.run_in_executor(None, _whois_lookup, host)
        except Exception as e:
            return CheckResult(
                check_id=self.id,
                status=Status.ERROR,
                score=0,
                severity=Severity.LOW,
                observed_value=f"WHOIS lookup failed: {type(e).__name__}",
                raw_data={"error": str(e)},
            )

        if not record.get("registrar") and not record.get("creation_date"):
            return CheckResult(
                check_id=self.id,
                status=Status.ERROR,
                score=0,
                severity=Severity.LOW,
                observed_value="no WHOIS data returned (TLD may not support WHOIS)",
                raw_data=record,
            )

        return CheckResult(
            check_id=self.id,
            status=Status.PASS,
            score=100,
            severity=Severity.INFO,
            observed_value=record.get("registrar") or "registered",
            expected_value="informational",
            raw_data=record,
        )


def _whois_lookup(host: str) -> dict[str, Any]:
    """Synchronous WHOIS lookup. Run in an executor to avoid blocking the loop."""
    w = whois.whois(host)

    name_servers = w.name_servers or []
    if isinstance(name_servers, str):
        name_servers = [name_servers]
    # Lowercase + dedup name servers — different TLDs return different cases.
    name_servers = sorted({ns.lower() for ns in name_servers if ns})

    return {
        "registrar": _first(w.registrar),
        "registrar_iana_id": _first(getattr(w, "registrar_iana_id", None)),
        "creation_date": _iso(_first(w.creation_date)),
        "expiration_date": _iso(_first(w.expiration_date)),
        "updated_date": _iso(_first(w.updated_date)),
        "name_servers": name_servers,
        "registrant_country": _first(getattr(w, "country", None)),
        "status": _normalize_status(w.status),
    }


def _first(value: Any) -> Any:
    if isinstance(value, list):
        return value[0] if value else None
    return value


def _iso(value: Any) -> str | None:
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.isoformat()
    return str(value)


def _normalize_status(value: Any) -> list[str]:
    if value is None:
        return []
    if isinstance(value, list):
        return [str(s) for s in value]
    return [str(value)]


register(WhoisCheck())
