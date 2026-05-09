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


EKU_NAMES = {
    "1.3.6.1.5.5.7.3.1": "TLS Web Server Authentication",
    "1.3.6.1.5.5.7.3.2": "TLS Web Client Authentication",
    "1.3.6.1.5.5.7.3.3": "Code Signing",
    "1.3.6.1.5.5.7.3.4": "Email Protection",
    "1.3.6.1.5.5.7.3.8": "Time Stamping",
    "1.3.6.1.5.5.7.3.9": "OCSP Signing",
}


def _fetch_cert(host: str, port: int) -> dict[str, Any]:
    """Synchronous TLS handshake + peer cert extraction. Returns JSON-safe dict.

    Pulls the cert in two forms:
      - dict (`getpeercert()`) — for stdlib-friendly fields like notAfter
      - DER bytes (`getpeercert(binary_form=True)`) — parsed via cryptography
        for serial number, SHA-256 fingerprint, EKU, and signature algorithm.
    """
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes

    ctx = ssl.create_default_context()
    try:
        with socket.create_connection((host, port), timeout=5) as sock:
            with ctx.wrap_socket(sock, server_hostname=host) as ssock:
                cert = ssock.getpeercert()
                cert_der = ssock.getpeercert(binary_form=True)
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

    # Cryptography-backed fields
    serial = None
    fingerprint = None
    ekus: list[str] = []
    sig_alg = None
    if cert_der:
        try:
            x = x509.load_der_x509_certificate(cert_der)
            # Serial as uppercase hex with colons every 2 chars (standard display)
            serial_hex = format(x.serial_number, "x").upper().zfill(2)
            if len(serial_hex) % 2:
                serial_hex = "0" + serial_hex
            serial = ":".join(
                serial_hex[i : i + 2] for i in range(0, len(serial_hex), 2)
            )
            fp_hex = x.fingerprint(hashes.SHA256()).hex().upper()
            fingerprint = ":".join(fp_hex[i : i + 2] for i in range(0, len(fp_hex), 2))
            try:
                eku_ext = x.extensions.get_extension_for_class(x509.ExtendedKeyUsage)
                ekus = [
                    EKU_NAMES.get(usage.dotted_string, usage.dotted_string)
                    for usage in eku_ext.value
                ]
            except x509.ExtensionNotFound:
                pass
            try:
                sig_alg = x.signature_hash_algorithm.name if x.signature_hash_algorithm else None
            except Exception:
                pass
        except Exception:
            pass

    return {
        "subject_cn": subject.get("commonName"),
        "issuer_cn": issuer.get("commonName"),
        "issuer_org": issuer.get("organizationName"),
        "not_before": not_before.isoformat(),
        "not_after": not_after.isoformat(),
        "san": san,
        "serial": serial,
        "fingerprint_sha256": fingerprint,
        "extended_key_usage": ekus,
        "signature_algorithm": sig_alg,
    }


register(CertCheck())
