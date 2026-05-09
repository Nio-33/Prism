"""infrastructure.cdn — CDN identification.

Detection signals are header-based — almost every CDN tags responses with a
distinctive header. Informational, not graded down for absence (a small site
doesn't need a CDN).
"""

from app.checks.base import BaseCheck, Category, CheckResult, ScanTarget, Severity, Status
from app.checks.registry import register

CDN_SIGNATURES = [
    ("cf-ray", "Cloudflare"),
    ("cf-cache-status", "Cloudflare"),
    ("server", "cloudflare", "Cloudflare"),
    ("x-amz-cf-id", "AWS CloudFront"),
    ("x-cache", "cloudfront", "AWS CloudFront"),
    ("x-fastly-request-id", "Fastly"),
    ("x-served-by", "fastly", "Fastly"),
    ("via", "fastly", "Fastly"),
    ("x-vercel-cache", "Vercel"),
    ("x-nf-request-id", "Netlify"),
    ("x-akamai-transformed", "Akamai"),
    ("server", "akamaihost", "Akamai"),
    ("x-cdn", "imperva", "Imperva"),
    ("x-bunnycdn-cache-status", "Bunny CDN"),
    ("server", "keycdn-engine", "KeyCDN"),
    ("x-azure-ref", "Azure CDN"),
]


class CDNCheck(BaseCheck):
    id = "infrastructure.cdn"
    category = Category.INFRASTRUCTURE
    name = "CDN"
    description = "Detects whether the response is served from a CDN edge."
    severity_when_failed = Severity.LOW
    weight = 0.15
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

        for sig in CDN_SIGNATURES:
            if len(sig) == 2:
                header, label = sig
                if page.header(header) is not None:
                    return CheckResult(
                        check_id=self.id,
                        status=Status.PASS,
                        score=100,
                        severity=Severity.INFO,
                        observed_value=label,
                        expected_value="informational",
                        raw_data={"cdn": label, "matched_header": header},
                    )
            else:
                header, needle, label = sig
                value = page.header(header)
                if value and needle.lower() in value.lower():
                    return CheckResult(
                        check_id=self.id,
                        status=Status.PASS,
                        score=100,
                        severity=Severity.INFO,
                        observed_value=label,
                        expected_value="informational",
                        raw_data={"cdn": label, "matched_header": header, "value": value},
                    )

        # No CDN detected — informational, partial credit (no penalty).
        return CheckResult(
            check_id=self.id,
            status=Status.PASS,
            score=80,
            severity=Severity.INFO,
            observed_value="no CDN detected",
            expected_value="informational",
            raw_data={"cdn": None},
        )


register(CDNCheck())
