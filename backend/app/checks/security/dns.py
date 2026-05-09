"""security.dns — SPF, DMARC, DNSSEC, CAA records.

Composite check: queries the four DNS records that signal a domain has the
basics of email-spoofing prevention (SPF, DMARC), zone integrity (DNSSEC), and
certificate-issuance control (CAA). Each contributes 25 points to the score.

V1 limitation: queries the input hostname as-given. SPF/DMARC are typically at
the registrable domain (eTLD+1) — if you scan `app.example.com`, you'll
correctly find no records there because they live at `example.com`. eTLD+1
extraction via a public-suffix list is a v1.1 polish.
"""

import asyncio
from typing import Any

import dns.asyncresolver
import dns.exception
import dns.resolver

from app.checks.base import BaseCheck, Category, CheckResult, ScanTarget, Severity, Status
from app.checks.registry import register

QUERY_TIMEOUT_SECONDS = 4.0


class DNSCheck(BaseCheck):
    id = "security.dns"
    category = Category.SECURITY
    name = "DNS security records"
    description = (
        "Checks for SPF, DMARC, DNSSEC, and CAA records — the DNS-level "
        "controls that prevent email spoofing and certificate misissuance."
    )
    severity_when_failed = Severity.MEDIUM
    weight = 0.10
    timeout_seconds = 18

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

        spf, dmarc, dnssec, caa = await asyncio.gather(
            _check_spf(host),
            _check_dmarc(host),
            _check_dnssec(host),
            _check_caa(host),
        )

        components: dict[str, dict[str, Any]] = {
            "spf": spf,
            "dmarc": dmarc,
            "dnssec": dnssec,
            "caa": caa,
        }
        passed = [k for k, v in components.items() if v["pass"]]
        score = round(100 * len(passed) / 4)

        if score == 100:
            status = Status.PASS
            severity = Severity.INFO
        elif score >= 75:
            status = Status.PASS
            severity = Severity.INFO
        elif score >= 50:
            status = Status.WARN
            severity = Severity.MEDIUM
        else:
            status = Status.FAIL
            severity = Severity.MEDIUM

        return CheckResult(
            check_id=self.id,
            status=status,
            score=score,
            severity=severity,
            observed_value=f"{len(passed)}/4 records present"
            + (f" ({', '.join(passed)})" if passed else ""),
            expected_value="SPF, DMARC, DNSSEC, CAA all present",
            raw_data=components,
            remediation_id=f"{self.id}.missing-records" if score < 100 else None,
        )


async def _check_spf(domain: str) -> dict[str, Any]:
    records = await _query_txt(domain)
    spf = [r for r in records if r.lower().startswith("v=spf1")]
    return {"pass": len(spf) > 0, "records": spf}


async def _check_dmarc(domain: str) -> dict[str, Any]:
    records = await _query_txt(f"_dmarc.{domain}")
    dmarc = [r for r in records if r.lower().startswith("v=dmarc1")]
    return {"pass": len(dmarc) > 0, "records": dmarc}


async def _check_dnssec(domain: str) -> dict[str, Any]:
    """Heuristic: presence of DNSKEY at the zone signals DNSSEC is on."""
    try:
        records = await _query(domain, "DNSKEY")
        return {"pass": len(records) > 0, "key_count": len(records)}
    except dns.exception.DNSException:
        return {"pass": False, "error": "DNSKEY query failed"}


async def _check_caa(domain: str) -> dict[str, Any]:
    try:
        records = await _query(domain, "CAA")
        return {"pass": len(records) > 0, "records": records}
    except dns.exception.DNSException as e:
        return {"pass": False, "error": str(e)}


async def _query_txt(name: str) -> list[str]:
    """TXT records may be split into multiple quoted strings — re-join them."""
    try:
        resolver = _build_resolver()
        answer = await resolver.resolve(name, "TXT")
    except (dns.resolver.NoAnswer, dns.resolver.NXDOMAIN, dns.resolver.NoNameservers):
        return []
    except dns.exception.DNSException:
        return []

    out: list[str] = []
    for rdata in answer:
        if hasattr(rdata, "strings"):
            out.append(b"".join(rdata.strings).decode("utf-8", errors="replace"))
        else:
            out.append(rdata.to_text().strip('"'))
    return out


async def _query(name: str, rtype: str) -> list[str]:
    try:
        resolver = _build_resolver()
        answer = await resolver.resolve(name, rtype)
    except (dns.resolver.NoAnswer, dns.resolver.NXDOMAIN, dns.resolver.NoNameservers):
        return []
    return [r.to_text() for r in answer]


def _build_resolver() -> dns.asyncresolver.Resolver:
    resolver = dns.asyncresolver.Resolver()
    resolver.timeout = QUERY_TIMEOUT_SECONDS
    resolver.lifetime = QUERY_TIMEOUT_SECONDS
    return resolver


register(DNSCheck())
