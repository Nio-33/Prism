"""security.cert — TLS certificate validity and expiry.

Validates that the certificate is trusted, matches the hostname, and is not
expiring within 30 days. Cert expiry is the most common high-impact production
incident in this category, so the severity for failures here is CRITICAL.
"""

import asyncio
import socket
import ssl
from datetime import datetime, timezone
from typing import Any

from app.checks.base import BaseCheck, Category, CheckResult, ScanTarget, Severity, Status
from app.checks.registry import register


class CertCheck(BaseCheck):
    id = "security.cert"
    category = Category.SECURITY
    name = "TLS certificate"
    description = "Validates the TLS certificate chain, hostname match, and expiry window."
    severity_when_failed = Severity.CRITICAL
    weight = 0.15
    timeout_seconds = 10

    async def run(self, target: ScanTarget) -> CheckResult:
        if target.scheme != "https":
            return CheckResult(
                check_id=self.id,
                status=Status.FAIL,
                score=0,
                severity=Severity.CRITICAL,
                observed_value="no certificate (http URL)",
                expected_value="valid TLS certificate",
                remediation_id=f"{self.id}.upgrade-to-https",
            )

        loop = asyncio.get_event_loop()
        info = await loop.run_in_executor(None, _fetch_cert, target.hostname, target.port)

        if "error" in info:
            return CheckResult(
                check_id=self.id,
                status=Status.FAIL,
                score=0,
                severity=Severity.CRITICAL,
                observed_value=info["error"],
                expected_value="trusted, hostname-matching certificate",
                raw_data=info,
                remediation_id=f"{self.id}.invalid-chain",
            )

        not_after_iso = info["not_after"]
        not_after = datetime.fromisoformat(not_after_iso)
        days_left = (not_after - datetime.now(timezone.utc)).days

        if days_left < 0:
            return CheckResult(
                check_id=self.id,
                status=Status.FAIL,
                score=0,
                severity=Severity.CRITICAL,
                observed_value=f"expired {-days_left} days ago",
                expected_value=">30 days remaining",
                raw_data=info,
                remediation_id=f"{self.id}.expired",
            )
        if days_left < 7:
            return CheckResult(
                check_id=self.id,
                status=Status.FAIL,
                score=20,
                severity=Severity.CRITICAL,
                observed_value=f"expires in {days_left} days",
                expected_value=">30 days remaining",
                raw_data=info,
                remediation_id=f"{self.id}.renewing-soon",
            )
        if days_left < 30:
            return CheckResult(
                check_id=self.id,
                status=Status.WARN,
                score=70,
                severity=Severity.HIGH,
                observed_value=f"expires in {days_left} days",
                expected_value=">30 days remaining",
                raw_data=info,
                remediation_id=f"{self.id}.renewing-soon",
            )
        return CheckResult(
            check_id=self.id,
            status=Status.PASS,
            score=100,
            severity=Severity.INFO,
            observed_value=f"valid, {days_left} days remaining",
            expected_value=">30 days remaining",
            raw_data=info,
        )


def _fetch_cert(host: str, port: int) -> dict[str, Any]:
    """Synchronous TLS handshake + peer cert extraction. Returns JSON-safe dict."""
    ctx = ssl.create_default_context()
    try:
        with socket.create_connection((host, port), timeout=5) as sock:
            with ctx.wrap_socket(sock, server_hostname=host) as ssock:
                cert = ssock.getpeercert()
    except ssl.SSLCertVerificationError as e:
        return {"error": f"certificate verification failed: {e.verify_message}"}
    except (OSError, ssl.SSLError) as e:
        return {"error": f"{type(e).__name__}: {e}"}

    if not cert:
        return {"error": "no certificate returned"}

    not_after = (
        datetime.strptime(cert["notAfter"], "%b %d %H:%M:%S %Y %Z").replace(tzinfo=timezone.utc)
    )
    not_before = (
        datetime.strptime(cert["notBefore"], "%b %d %H:%M:%S %Y %Z").replace(tzinfo=timezone.utc)
    )

    san = [v for k, v in cert.get("subjectAltName", []) if k == "DNS"]
    subject = {k: v for tup in cert.get("subject", []) for k, v in tup}
    issuer = {k: v for tup in cert.get("issuer", []) for k, v in tup}

    return {
        "subject_cn": subject.get("commonName"),
        "issuer_cn": issuer.get("commonName"),
        "issuer_org": issuer.get("organizationName"),
        "not_before": not_before.isoformat(),
        "not_after": not_after.isoformat(),
        "san": san,
    }


register(CertCheck())
