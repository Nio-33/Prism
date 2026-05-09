"""security.hsts — Strict-Transport-Security header.

Verifies HSTS is set with max-age >= 6 months and includeSubDomains. Bonus
points for `preload`. Uses the shared page fetch on `ScanTarget`.
"""

from typing import Any

from app.checks.base import BaseCheck, Category, CheckResult, ScanTarget, Severity, Status
from app.checks.registry import register

SIX_MONTHS_SECONDS = 15_552_000  # 6 * 30 * 24 * 3600


class HSTSCheck(BaseCheck):
    id = "security.hsts"
    category = Category.SECURITY
    name = "HSTS header"
    description = (
        "Verifies Strict-Transport-Security is set with max-age >= 6 months "
        "and includeSubDomains."
    )
    severity_when_failed = Severity.HIGH
    weight = 0.08
    timeout_seconds = 10

    async def run(self, target: ScanTarget) -> CheckResult:
        if target.scheme != "https":
            return CheckResult(
                check_id=self.id,
                status=Status.FAIL,
                score=0,
                severity=Severity.HIGH,
                observed_value="not applicable (http URL)",
                expected_value="https with HSTS",
                remediation_id=f"{self.id}.upgrade-to-https",
            )

        page = await target.fetch_page()
        if page.error:
            return CheckResult(
                check_id=self.id,
                status=Status.ERROR,
                score=0,
                severity=Severity.LOW,
                observed_value=page.error,
                raw_data={"error": page.error},
            )

        header = page.header("strict-transport-security")
        if not header:
            return CheckResult(
                check_id=self.id,
                status=Status.FAIL,
                score=0,
                severity=Severity.HIGH,
                observed_value="header absent",
                expected_value=f"max-age >= {SIX_MONTHS_SECONDS}; includeSubDomains; preload",
                raw_data={"http_status": page.status_code},
                remediation_id=f"{self.id}.missing",
            )

        directives = parse_hsts(header)
        max_age = directives["max_age"]
        include_subs = directives["include_subdomains"]
        preload = directives["preload"]

        raw = {
            "header": header,
            "max_age": max_age,
            "include_subdomains": include_subs,
            "preload": preload,
            "http_status": page.status_code,
        }

        if max_age < SIX_MONTHS_SECONDS:
            return CheckResult(
                check_id=self.id,
                status=Status.FAIL,
                score=30,
                severity=Severity.HIGH,
                observed_value=f"max-age={max_age} (< 6 months)",
                expected_value=f"max-age >= {SIX_MONTHS_SECONDS}",
                raw_data=raw,
                remediation_id=f"{self.id}.short-max-age",
            )
        if not include_subs:
            return CheckResult(
                check_id=self.id,
                status=Status.WARN,
                score=60,
                severity=Severity.MEDIUM,
                observed_value=f"max-age={max_age}, no includeSubDomains",
                expected_value="includeSubDomains + preload",
                raw_data=raw,
                remediation_id=f"{self.id}.no-subdomains",
            )
        if not preload:
            return CheckResult(
                check_id=self.id,
                status=Status.PASS,
                score=90,
                severity=Severity.INFO,
                observed_value=f"max-age={max_age}, includeSubDomains",
                expected_value="includeSubDomains + preload",
                raw_data=raw,
                remediation_id=f"{self.id}.preload",
            )
        return CheckResult(
            check_id=self.id,
            status=Status.PASS,
            score=100,
            severity=Severity.INFO,
            observed_value=f"max-age={max_age}, includeSubDomains, preload",
            expected_value="includeSubDomains + preload",
            raw_data=raw,
        )


def parse_hsts(header: str) -> dict[str, Any]:
    """Parse a Strict-Transport-Security header into directives.

    Directive names are case-insensitive per RFC 6797.
    """
    out: dict[str, Any] = {"max_age": 0, "include_subdomains": False, "preload": False}
    for raw_part in header.split(";"):
        part = raw_part.strip()
        if not part:
            continue
        if "=" in part:
            key, _, value = part.partition("=")
            if key.strip().lower() == "max-age":
                try:
                    out["max_age"] = int(value.strip().strip('"'))
                except ValueError:
                    pass
        else:
            lower = part.lower()
            if lower == "includesubdomains":
                out["include_subdomains"] = True
            elif lower == "preload":
                out["preload"] = True
    return out


register(HSTSCheck())
