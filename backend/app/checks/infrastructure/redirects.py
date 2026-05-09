"""infrastructure.redirects — redirect chain analysis.

Follows the redirect chain manually (not httpx auto-follow) so we can inspect
each hop. Flags:
  - HTTP -> HTTPS upgrade redirects (good)
  - HTTPS -> HTTP downgrade redirects (bad — leaks sensitive transport)
  - Long redirect chains (>3 hops = costly, often misconfigured)
  - Redirect loops (max-hop guard)
"""

from urllib.parse import urlparse, urljoin

import httpx

from app.checks.base import BaseCheck, Category, CheckResult, ScanTarget, Severity, Status
from app.checks.registry import register

MAX_HOPS = 6


class RedirectsCheck(BaseCheck):
    id = "infrastructure.redirects"
    category = Category.INFRASTRUCTURE
    name = "Redirect chain"
    description = (
        "Inspects the redirect chain — flags HTTPS->HTTP downgrades, long chains, "
        "and loops."
    )
    severity_when_failed = Severity.MEDIUM
    weight = 0.20
    timeout_seconds = 15

    async def run(self, target: ScanTarget) -> CheckResult:
        chain = await _follow_chain(target.url)

        if chain["error"]:
            return CheckResult(
                check_id=self.id,
                status=Status.ERROR,
                score=0,
                severity=Severity.LOW,
                observed_value=chain["error"],
                raw_data=chain,
            )

        hops = chain["hops"]
        downgrade = chain["has_downgrade"]
        looped = chain["looped"]

        if looped:
            return CheckResult(
                check_id=self.id,
                status=Status.FAIL,
                score=20,
                severity=Severity.HIGH,
                observed_value=f"redirect loop after {len(hops)} hops",
                expected_value="terminal response within 3 hops",
                raw_data=chain,
                remediation_id=f"{self.id}.loop",
            )
        if downgrade:
            return CheckResult(
                check_id=self.id,
                status=Status.FAIL,
                score=30,
                severity=Severity.HIGH,
                observed_value="HTTPS->HTTP downgrade detected",
                expected_value="no protocol downgrade",
                raw_data=chain,
                remediation_id=f"{self.id}.downgrade",
            )
        if len(hops) >= 4:
            return CheckResult(
                check_id=self.id,
                status=Status.WARN,
                score=70,
                severity=Severity.LOW,
                observed_value=f"{len(hops)} hops (slow + indicates misconfiguration)",
                expected_value="<= 2 hops",
                raw_data=chain,
                remediation_id=f"{self.id}.long-chain",
            )
        return CheckResult(
            check_id=self.id,
            status=Status.PASS,
            score=100,
            severity=Severity.INFO,
            observed_value=f"{len(hops)} hops, terminal {chain['final_status']}",
            expected_value="<= 2 hops",
            raw_data=chain,
        )


async def _follow_chain(start_url: str) -> dict:
    chain: dict = {
        "hops": [],
        "has_downgrade": False,
        "looped": False,
        "final_status": None,
        "error": None,
    }
    seen: set[str] = set()
    current = start_url

    try:
        async with httpx.AsyncClient(
            timeout=8.0, follow_redirects=False, verify=False
        ) as client:
            for _ in range(MAX_HOPS):
                if current in seen:
                    chain["looped"] = True
                    return chain
                seen.add(current)

                resp = await client.get(current)
                chain["hops"].append({"url": current, "status": resp.status_code})

                if 300 <= resp.status_code < 400 and "location" in resp.headers:
                    location = resp.headers["location"]
                    next_url = urljoin(current, location)
                    if (
                        urlparse(current).scheme == "https"
                        and urlparse(next_url).scheme == "http"
                    ):
                        chain["has_downgrade"] = True
                    current = next_url
                    continue

                chain["final_status"] = resp.status_code
                return chain

            chain["looped"] = True
            return chain
    except httpx.HTTPError as e:
        chain["error"] = f"{type(e).__name__}: {e}"
        return chain


register(RedirectsCheck())
