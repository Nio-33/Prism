"""security.permissions_policy — Permissions-Policy presence."""

from app.checks.base import BaseCheck, Category, CheckResult, ScanTarget, Severity, Status
from app.checks.registry import register


class PermissionsPolicyCheck(BaseCheck):
    id = "security.permissions_policy"
    category = Category.SECURITY
    name = "Permissions-Policy"
    description = (
        "Verifies Permissions-Policy is set, restricting which browser features "
        "the page and its iframes can use."
    )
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

        header = page.header("permissions-policy")
        feature_policy = page.header("feature-policy")

        if header:
            display = header[:80] + ("..." if len(header) > 80 else "")
            return CheckResult(
                check_id=self.id,
                status=Status.PASS,
                score=100,
                severity=Severity.INFO,
                observed_value=display,
                expected_value="Permissions-Policy header set",
                raw_data={"header": header, "directive_count": header.count(",") + 1},
            )
        if feature_policy:
            return CheckResult(
                check_id=self.id,
                status=Status.WARN,
                score=60,
                severity=Severity.LOW,
                observed_value="legacy Feature-Policy only",
                expected_value="Permissions-Policy",
                raw_data={"feature_policy": feature_policy},
                remediation_id=f"{self.id}.upgrade-from-feature-policy",
            )
        return CheckResult(
            check_id=self.id,
            status=Status.FAIL,
            score=0,
            severity=Severity.LOW,
            observed_value="header absent",
            expected_value="Permissions-Policy",
            remediation_id=f"{self.id}.missing",
        )


register(PermissionsPolicyCheck())
