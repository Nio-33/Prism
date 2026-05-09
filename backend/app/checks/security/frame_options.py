"""security.frame_options — clickjacking protection via X-Frame-Options or CSP frame-ancestors."""

from app.checks.base import BaseCheck, Category, CheckResult, ScanTarget, Severity, Status
from app.checks.registry import register

VALID_XFO = {"deny", "sameorigin"}


class FrameOptionsCheck(BaseCheck):
    id = "security.frame_options"
    category = Category.SECURITY
    name = "Clickjacking protection"
    description = (
        "Verifies X-Frame-Options or CSP frame-ancestors prevents the page from "
        "being embedded by other origins."
    )
    severity_when_failed = Severity.MEDIUM
    weight = 0.05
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

        xfo = page.header("x-frame-options")
        csp = (page.header("content-security-policy") or "").lower()
        has_frame_ancestors = "frame-ancestors" in csp

        if has_frame_ancestors:
            return CheckResult(
                check_id=self.id,
                status=Status.PASS,
                score=100,
                severity=Severity.INFO,
                observed_value="CSP frame-ancestors",
                expected_value="X-Frame-Options or CSP frame-ancestors",
                raw_data={"x_frame_options": xfo, "csp_has_frame_ancestors": True},
            )
        if xfo and xfo.strip().lower() in VALID_XFO:
            return CheckResult(
                check_id=self.id,
                status=Status.PASS,
                score=90,
                severity=Severity.INFO,
                observed_value=f"X-Frame-Options: {xfo}",
                expected_value="DENY, SAMEORIGIN, or CSP frame-ancestors",
                raw_data={"x_frame_options": xfo},
            )
        return CheckResult(
            check_id=self.id,
            status=Status.FAIL,
            score=0,
            severity=Severity.MEDIUM,
            observed_value=xfo if xfo else "no clickjacking protection",
            expected_value="X-Frame-Options DENY/SAMEORIGIN or CSP frame-ancestors",
            raw_data={"x_frame_options": xfo, "csp_has_frame_ancestors": False},
            remediation_id=f"{self.id}.missing",
        )


register(FrameOptionsCheck())
