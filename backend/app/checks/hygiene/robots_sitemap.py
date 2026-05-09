"""hygiene.robots_sitemap — robots.txt and sitemap.xml validity.

We fetch /robots.txt and /sitemap.xml at the apex and check they exist + parse
roughly. We don't validate the full sitemap schema (that's a v1.1 polish);
just confirm there's something there.
"""

from urllib.parse import urlparse

import httpx

from app.checks.base import BaseCheck, Category, CheckResult, ScanTarget, Severity, Status
from app.checks.registry import register


class RobotsSitemapCheck(BaseCheck):
    id = "hygiene.robots_sitemap"
    category = Category.HYGIENE
    name = "robots.txt + sitemap.xml"
    description = "Verifies /robots.txt and /sitemap.xml exist and look valid."
    severity_when_failed = Severity.LOW
    weight = 0.15
    timeout_seconds = 10

    async def run(self, target: ScanTarget) -> CheckResult:
        parsed = urlparse(target.url)
        base = f"{parsed.scheme}://{parsed.netloc}"

        async with httpx.AsyncClient(
            timeout=6.0, follow_redirects=True, verify=False
        ) as client:
            robots = await _fetch(client, f"{base}/robots.txt")
            sitemap = await _fetch(client, f"{base}/sitemap.xml")

        # Validity heuristics
        robots_valid = (
            robots["status"] == 200
            and "user-agent" in (robots["body"] or "").lower()
        )
        sitemap_in_robots = "sitemap:" in (robots["body"] or "").lower()
        sitemap_valid = (
            sitemap["status"] == 200
            and "<urlset" in (sitemap["body"] or "").lower()
            or sitemap_in_robots
        )

        raw = {
            "robots": {"status": robots["status"], "valid": robots_valid},
            "sitemap": {"status": sitemap["status"], "valid": sitemap_valid},
            "sitemap_in_robots": sitemap_in_robots,
        }

        score = 0
        if robots_valid:
            score += 50
        if sitemap_valid:
            score += 50

        if score == 100:
            status = Status.PASS
            obs = "robots.txt + sitemap.xml present"
        elif score >= 50:
            status = Status.WARN
            obs = "robots.txt OK, sitemap missing" if robots_valid else "sitemap OK, robots missing"
        else:
            status = Status.FAIL
            obs = "neither robots.txt nor sitemap.xml present"

        return CheckResult(
            check_id=self.id,
            status=status,
            score=score,
            severity=Severity.LOW,
            observed_value=obs,
            expected_value="both present and valid",
            raw_data=raw,
            remediation_id=None if score == 100 else f"{self.id}.missing",
        )


async def _fetch(client: httpx.AsyncClient, url: str) -> dict:
    try:
        resp = await client.get(url)
        return {"status": resp.status_code, "body": resp.text[:5000]}
    except httpx.HTTPError:
        return {"status": None, "body": None}


register(RobotsSitemapCheck())
