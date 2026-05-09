"""hygiene.sri — Subresource Integrity hashes on external scripts.

External `<script src="...">` tags should have an `integrity` attribute so a
compromised CDN can't inject malicious code. We don't require SRI for first-
party scripts (same origin) since the page itself is the trust boundary.
"""

import re
from urllib.parse import urlparse

from app.checks.base import BaseCheck, Category, CheckResult, ScanTarget, Severity, Status
from app.checks.registry import register

SCRIPT_TAG_RE = re.compile(r"<script\b[^>]*>", re.IGNORECASE)


class SRICheck(BaseCheck):
    id = "hygiene.sri"
    category = Category.HYGIENE
    name = "Subresource Integrity"
    description = (
        "Verifies external <script> tags have integrity attributes (SRI hashes)."
    )
    severity_when_failed = Severity.LOW
    weight = 0.20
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

        page_host = target.hostname.lower()
        external_scripts: list[dict] = []
        for tag in SCRIPT_TAG_RE.findall(page.body or ""):
            src_match = re.search(r"""\bsrc=["']([^"']+)["']""", tag, re.IGNORECASE)
            if not src_match:
                continue
            src = src_match.group(1)
            src_host = urlparse(src).hostname or ""
            # First-party = same host or no host (relative URL).
            if not src_host or src_host.lower() == page_host:
                continue
            has_integrity = "integrity=" in tag.lower()
            external_scripts.append({"src": src, "has_integrity": has_integrity})

        if not external_scripts:
            return CheckResult(
                check_id=self.id,
                status=Status.PASS,
                score=100,
                severity=Severity.INFO,
                observed_value="no external scripts",
                expected_value="every external script has integrity",
                raw_data={"external_count": 0},
            )

        missing = [s for s in external_scripts if not s["has_integrity"]]
        if not missing:
            return CheckResult(
                check_id=self.id,
                status=Status.PASS,
                score=100,
                severity=Severity.INFO,
                observed_value=f"{len(external_scripts)} external scripts, all with SRI",
                expected_value="every external script has integrity",
                raw_data={"scripts": external_scripts},
            )

        # Score: 100 - 10 per missing, floor at 30 unless every script is missing.
        score = max(30, 100 - 10 * len(missing))
        if len(missing) == len(external_scripts):
            score = min(score, 50)
        return CheckResult(
            check_id=self.id,
            status=Status.WARN,
            score=score,
            severity=Severity.LOW,
            observed_value=f"{len(missing)} of {len(external_scripts)} external scripts missing integrity",
            expected_value="every external script has integrity",
            raw_data={"scripts": external_scripts, "missing_count": len(missing)},
            remediation_id=f"{self.id}.missing",
        )


register(SRICheck())
