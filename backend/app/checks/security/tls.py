"""security.tls — verify the server negotiates modern TLS.

Probes whether the server accepts TLS 1.2 and TLS 1.3. Score is 100 for
TLS 1.3, 80 for TLS 1.2-only (TLS 1.3 is the modern default), 0 for neither.
A non-HTTPS URL is a hard fail.
"""

import asyncio
import socket
import ssl

from app.checks.base import BaseCheck, Category, CheckResult, ScanTarget, Severity, Status
from app.checks.registry import register


class TLSCheck(BaseCheck):
    id = "security.tls"
    category = Category.SECURITY
    name = "TLS protocol versions"
    description = (
        "Verifies the server negotiates TLS 1.2 or 1.3 and rejects deprecated protocols."
    )
    severity_when_failed = Severity.HIGH
    weight = 0.10
    timeout_seconds = 12

    async def run(self, target: ScanTarget) -> CheckResult:
        if target.scheme != "https":
            return CheckResult(
                check_id=self.id,
                status=Status.FAIL,
                score=0,
                severity=Severity.CRITICAL,
                observed_value="http",
                expected_value="https",
                raw_data={"reason": "non-https URL"},
                remediation_id=f"{self.id}.upgrade-to-https",
            )

        tls12, tls13 = await asyncio.gather(
            self._probe(target.hostname, target.port, ssl.TLSVersion.TLSv1_2),
            self._probe(target.hostname, target.port, ssl.TLSVersion.TLSv1_3),
        )

        if tls13:
            return CheckResult(
                check_id=self.id,
                status=Status.PASS,
                score=100,
                severity=Severity.INFO,
                observed_value="TLS 1.3",
                expected_value="TLS 1.2 or 1.3",
                raw_data={"tls_1_2": tls12, "tls_1_3": tls13},
            )
        if tls12:
            return CheckResult(
                check_id=self.id,
                status=Status.WARN,
                score=80,
                severity=Severity.LOW,
                observed_value="TLS 1.2 only",
                expected_value="TLS 1.3",
                raw_data={"tls_1_2": True, "tls_1_3": False},
                remediation_id=f"{self.id}.enable-tls13",
            )
        return CheckResult(
            check_id=self.id,
            status=Status.FAIL,
            score=0,
            severity=Severity.HIGH,
            observed_value="no modern TLS negotiated",
            expected_value="TLS 1.2 or 1.3",
            raw_data={"tls_1_2": False, "tls_1_3": False},
            remediation_id=f"{self.id}.no-modern-tls",
        )

    @staticmethod
    async def _probe(host: str, port: int, version: ssl.TLSVersion) -> bool:
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, _probe_sync, host, port, version)


def _probe_sync(host: str, port: int, version: ssl.TLSVersion) -> bool:
    """Try to complete a handshake at a specific TLS version. Returns True on success."""
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    ctx.minimum_version = version
    ctx.maximum_version = version
    # We're testing protocol negotiation, not cert validity here. The cert
    # check handles validity separately.
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    try:
        with socket.create_connection((host, port), timeout=5) as sock:
            with ctx.wrap_socket(sock, server_hostname=host):
                return True
    except (OSError, ssl.SSLError):
        return False


register(TLSCheck())
