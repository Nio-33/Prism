"""infrastructure.http_headers — full HTTP response headers dump.

Purely informational: surface every response header so the Evidence Grid
can show the same "Headers" panel Web Check has. Reuses `target.fetch_page()`
so this doesn't generate a new request.
"""

from app.checks.base import BaseCheck, Category, CheckResult, ScanTarget, Severity, Status
from app.checks.registry import register


class HTTPHeadersCheck(BaseCheck):
    id = "infrastructure.http_headers"
    category = Category.INFRASTRUCTURE
    name = "HTTP Response Headers"
    description = "Captures the full set of HTTP response headers for inspection."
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

        return CheckResult(
            check_id=self.id,
            status=Status.PASS,
            score=100,
            severity=Severity.INFO,
            observed_value=f"{len(page.headers)} headers, status {page.status_code}",
            expected_value="informational",
            raw_data={
                "status_code": page.status_code,
                "headers": page.headers,
                "set_cookie_count": len(page.set_cookie_lines),
            },
        )


register(HTTPHeadersCheck())
