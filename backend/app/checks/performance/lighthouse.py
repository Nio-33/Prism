"""performance.lighthouse — registration only.

The actual subprocess runner lives in `app.workers.lighthouse_worker` because
Lighthouse needs the Chromium-equipped container, not the lightweight default
worker. This BaseCheck subclass exists so the registry knows about it (for
weighting + the /api/checks listing) but its `dispatch_queue` is set to
`"lighthouse"`, which tells `scan_worker` to enqueue a Lighthouse job rather
than awaiting `run()` inline.
"""

from app.checks.base import BaseCheck, Category, CheckResult, ScanTarget, Severity
from app.checks.registry import register


class LighthouseCheck(BaseCheck):
    id = "performance.lighthouse"
    category = Category.PERFORMANCE
    name = "Lighthouse audit"
    description = (
        "Runs Lighthouse against the URL in headless Chromium. Surfaces "
        "Performance, Accessibility, Best Practices, and SEO scores plus "
        "Core Web Vitals."
    )
    severity_when_failed = Severity.LOW
    weight = 1.0  # only check in performance category
    timeout_seconds = 120
    dispatch_queue = "lighthouse"

    async def run(self, target: ScanTarget) -> CheckResult:  # pragma: no cover
        raise NotImplementedError(
            "Lighthouse is dispatched to the 'lighthouse' RQ queue — "
            "see app.workers.lighthouse_worker"
        )


register(LighthouseCheck())
