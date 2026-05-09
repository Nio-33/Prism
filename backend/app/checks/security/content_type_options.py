"""security.content_type_options — X-Content-Type-Options: nosniff."""

from app.checks.base import BaseCheck, Category, CheckResult, ScanTarget, Severity, Status
from app.checks.registry import register


class ContentTypeOptionsCheck(BaseCheck):
    id = "security.content_type_options"
    category = Category.SECURITY
    name = "X-Content-Type-Options"
    description = (
        "Verifies X-Content-Type-Options: nosniff is set to prevent MIME sniffing."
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

        header = page.header("x-content-type-options")
        if header and header.strip().lower() == "nosniff":
            return CheckResult(
                check_id=self.id,
                status=Status.PASS,
                score=100,
                severity=Severity.INFO,
                observed_value="nosniff",
                expected_value="nosniff",
                raw_data={"header": header},
            )
        return CheckResult(
            check_id=self.id,
            status=Status.FAIL,
            score=0,
            severity=Severity.LOW,
            observed_value=header if header else "header absent",
            expected_value="nosniff",
            raw_data={"header": header},
            remediation_id=f"{self.id}.missing",
        )


register(ContentTypeOptionsCheck())
