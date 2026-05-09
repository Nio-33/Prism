"""infrastructure.server_location — geographic location of the resolved server.

V1: resolves hostname → IP, then queries the IPinfo-style free service. We use
ip-api.com for v1 (no API key, 45 req/min/IP — fine for our scale; tighten or
self-host the lookup for the canonical hosted instance if rate limits bite).

This check is informational. The Africa-context wedge (v2) will surface
geographic distance from key markets here.
"""

import socket
from typing import Any

import httpx

from app.checks.base import BaseCheck, Category, CheckResult, ScanTarget, Severity, Status
from app.checks.registry import register


class ServerLocationCheck(BaseCheck):
    id = "infrastructure.server_location"
    category = Category.INFRASTRUCTURE
    name = "Server location"
    description = "Resolves the server IP and reports its geographic location."
    severity_when_failed = Severity.LOW
    weight = 0.15
    timeout_seconds = 10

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

        try:
            ip = socket.gethostbyname(host)
        except socket.gaierror as e:
            return CheckResult(
                check_id=self.id,
                status=Status.ERROR,
                score=0,
                severity=Severity.LOW,
                observed_value=f"DNS resolution failed: {e}",
            )

        info = await _lookup(ip)
        if "error" in info:
            return CheckResult(
                check_id=self.id,
                status=Status.PASS,
                score=80,
                severity=Severity.INFO,
                observed_value=f"{ip} (geo lookup unavailable)",
                expected_value="informational",
                raw_data={"ip": ip, "error": info["error"]},
            )

        location_str = ", ".join(p for p in (info.get("city"), info.get("country")) if p)
        return CheckResult(
            check_id=self.id,
            status=Status.PASS,
            score=100,
            severity=Severity.INFO,
            observed_value=f"{location_str or 'unknown'} ({ip})",
            expected_value="informational",
            raw_data={"ip": ip, **info},
        )


async def _lookup(ip: str) -> dict[str, Any]:
    try:
        async with httpx.AsyncClient(timeout=4.0) as client:
            resp = await client.get(f"http://ip-api.com/json/{ip}?fields=status,country,countryCode,city,org,as")
            data = resp.json()
            if data.get("status") != "success":
                return {"error": data.get("message", "unknown")}
            return {
                "country": data.get("country"),
                "country_code": data.get("countryCode"),
                "city": data.get("city"),
                "org": data.get("org"),
                "asn": data.get("as"),
            }
    except (httpx.HTTPError, ValueError) as e:
        return {"error": f"{type(e).__name__}: {e}"}


register(ServerLocationCheck())
