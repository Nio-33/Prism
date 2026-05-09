"""infrastructure.dns_records — full DNS record inventory.

Separate from `security.dns` (which scores SPF/DMARC/DNSSEC/CAA). This one
is purely informational: dump A, AAAA, MX, NS, SOA, TXT records so the
Evidence Grid can show the same DNS panel Web Check has.
"""

import asyncio
from typing import Any

import dns.asyncresolver
import dns.exception
import dns.resolver

from app.checks.base import BaseCheck, Category, CheckResult, ScanTarget, Severity, Status
from app.checks.registry import register

QUERY_TIMEOUT_SECONDS = 4.0


class DNSRecordsCheck(BaseCheck):
    id = "infrastructure.dns_records"
    category = Category.INFRASTRUCTURE
    name = "DNS Records"
    description = "Lists A, AAAA, MX, NS, SOA, and TXT records for the domain."
    severity_when_failed = Severity.LOW
    weight = 0.03
    timeout_seconds = 15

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

        a, aaaa, mx, ns, soa, txt = await asyncio.gather(
            _query(host, "A"),
            _query(host, "AAAA"),
            _query(host, "MX"),
            _query(host, "NS"),
            _query(host, "SOA"),
            _query(host, "TXT"),
        )

        summary = (
            f"{len(a)} A · {len(aaaa)} AAAA · {len(mx)} MX · "
            f"{len(ns)} NS · {len(txt)} TXT"
        )

        return CheckResult(
            check_id=self.id,
            status=Status.PASS,
            score=100,
            severity=Severity.INFO,
            observed_value=summary,
            expected_value="informational",
            raw_data={
                "a": a,
                "aaaa": aaaa,
                "mx": mx,
                "ns": ns,
                "soa": soa,
                "txt": txt,
            },
        )


async def _query(name: str, rtype: str) -> list[Any]:
    try:
        resolver = dns.asyncresolver.Resolver()
        resolver.timeout = QUERY_TIMEOUT_SECONDS
        resolver.lifetime = QUERY_TIMEOUT_SECONDS
        answer = await resolver.resolve(name, rtype)
    except (dns.resolver.NoAnswer, dns.resolver.NXDOMAIN, dns.resolver.NoNameservers):
        return []
    except dns.exception.DNSException:
        return []

    out: list[Any] = []
    for rdata in answer:
        if rtype == "MX":
            out.append({
                "priority": rdata.preference,
                "exchange": str(rdata.exchange).rstrip("."),
            })
        elif rtype == "TXT":
            text = b"".join(rdata.strings).decode("utf-8", errors="replace") \
                if hasattr(rdata, "strings") else rdata.to_text().strip('"')
            out.append(text)
        elif rtype == "SOA":
            out.append({
                "mname": str(rdata.mname).rstrip("."),
                "rname": str(rdata.rname).rstrip("."),
                "serial": rdata.serial,
            })
        else:
            out.append(rdata.to_text().rstrip("."))
    return out


register(DNSRecordsCheck())
