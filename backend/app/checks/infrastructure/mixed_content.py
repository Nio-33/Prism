"""infrastructure.mixed_content — http:// resources on https:// pages.

Mixed content was deprecated by browsers years ago but still slips into
production via copy-pasted snippets. We scan the rendered HTML body for
src/href attributes pointing at http:// URLs.
"""

import re

from app.checks.base import BaseCheck, Category, CheckResult, ScanTarget, Severity, Status
from app.checks.registry import register

# Match src="http://..." or href='http://...' — single OR double quotes.
HTTP_RESOURCE_RE = re.compile(
    r"""(?P<attr>src|href)\s*=\s*["'](?P<url>http://[^"']+)""",
    re.IGNORECASE,
)


class MixedContentCheck(BaseCheck):
    id = "infrastructure.mixed_content"
    category = Category.INFRASTRUCTURE
    name = "Mixed content"
    description = (
        "Scans the page HTML for http:// resources loaded by an https:// page."
    )
    severity_when_failed = Severity.MEDIUM
    weight = 0.20
    timeout_seconds = 10

    async def run(self, target: ScanTarget) -> CheckResult:
        if target.scheme != "https":
            return CheckResult(
                check_id=self.id,
                status=Status.PASS,
                score=100,
                severity=Severity.INFO,
                observed_value="not applicable (http page)",
                expected_value="no http:// resources on https:// page",
                raw_data={"reason": "not an https URL"},
            )

        page = await target.fetch_page()
        if page.error:
            return CheckResult(
                check_id=self.id,
                status=Status.ERROR,
                score=0,
                severity=Severity.LOW,
                observed_value=page.error,
            )

        matches = HTTP_RESOURCE_RE.findall(page.body)
        unique_urls = sorted({url for _, url in matches})

        if not unique_urls:
            return CheckResult(
                check_id=self.id,
                status=Status.PASS,
                score=100,
                severity=Severity.INFO,
                observed_value="no mixed content",
                expected_value="no http:// resources on https:// page",
                raw_data={"http_resource_count": 0},
            )

        # Cap displayed list at 10; full set in raw_data.
        sample = unique_urls[:10]
        score = max(0, 100 - 15 * len(unique_urls))
        return CheckResult(
            check_id=self.id,
            status=Status.FAIL if score < 60 else Status.WARN,
            score=score,
            severity=Severity.MEDIUM,
            observed_value=f"{len(unique_urls)} mixed-content resource(s)",
            expected_value="0 http:// resources",
            raw_data={
                "http_resource_count": len(unique_urls),
                "sample": sample,
                "all": unique_urls,
            },
            remediation_id=f"{self.id}.found",
        )


register(MixedContentCheck())
