"""security.referrer_policy — Referrer-Policy header strictness."""

from app.checks.base import BaseCheck, Category, CheckResult, ScanTarget, Severity, Status
from app.checks.registry import register

# Policies that don't leak the full URL on cross-origin navigation.
STRICT_POLICIES = {
    "no-referrer",
    "no-referrer-when-downgrade",
    "same-origin",
    "strict-origin",
    "strict-origin-when-cross-origin",
}
LOOSE_POLICIES = {
    "origin",
    "origin-when-cross-origin",
    "unsafe-url",
}


class ReferrerPolicyCheck(BaseCheck):
    id = "security.referrer_policy"
    category = Category.SECURITY
    name = "Referrer-Policy"
    description = "Verifies Referrer-Policy is set to a strict value."
    severity_when_failed = Severity.LOW
    weight = 0.03
    timeout_seconds = 10

    async def run(self, target: ScanTarget) -> CheckResult:
        page = await target.fetch_page()
        if page.error:
            return CheckResult(
                check_id=self.id,
                status=Status.ERROR,
                score=0,
                severity=Severity.LOW,
                observed_value=page.error,
            )

        header = page.header("referrer-policy")
        if not header:
            return CheckResult(
                check_id=self.id,
                status=Status.FAIL,
                score=0,
                severity=Severity.LOW,
                observed_value="header absent",
                expected_value="strict-origin-when-cross-origin",
                remediation_id=f"{self.id}.missing",
            )

        # Multi-value header: per spec, the last supported token wins.
        policies = [p.strip().lower() for p in header.split(",") if p.strip()]
        effective = policies[-1] if policies else ""
        raw = {"header": header, "effective_policy": effective}

        if effective in STRICT_POLICIES:
            return CheckResult(
                check_id=self.id,
                status=Status.PASS,
                score=100,
                severity=Severity.INFO,
                observed_value=effective,
                expected_value="a strict referrer policy",
                raw_data=raw,
            )
        if effective in LOOSE_POLICIES:
            return CheckResult(
                check_id=self.id,
                status=Status.WARN,
                score=60,
                severity=Severity.LOW,
                observed_value=effective,
                expected_value="strict-origin-when-cross-origin or stricter",
                raw_data=raw,
                remediation_id=f"{self.id}.loose",
            )
        return CheckResult(
            check_id=self.id,
            status=Status.WARN,
            score=40,
            severity=Severity.LOW,
            observed_value=effective or header,
            expected_value="a recognized referrer policy",
            raw_data=raw,
            remediation_id=f"{self.id}.unknown",
        )


register(ReferrerPolicyCheck())
