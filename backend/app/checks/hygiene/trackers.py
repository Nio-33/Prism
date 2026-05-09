"""hygiene.trackers — third-party tracker / analytics inventory.

We don't penalize tracker presence (consent + Permissions-Policy is the
controlling concern, covered elsewhere) — we surface what's loaded so the
operator can audit. Score is INFO, capped at 100 unless the count is absurd
(more than 10 distinct trackers = WARN).
"""

import re
from typing import Any

from app.checks.base import BaseCheck, Category, CheckResult, ScanTarget, Severity, Status
from app.checks.registry import register

# Tracker domain → label.
TRACKER_PATTERNS = [
    (re.compile(r"google-analytics\.com|googletagmanager\.com"), "Google Analytics / GTM"),
    (re.compile(r"googletagservices\.com"), "Google Ads"),
    (re.compile(r"doubleclick\.net"), "DoubleClick"),
    (re.compile(r"facebook\.net|connect\.facebook\.net"), "Facebook Pixel"),
    (re.compile(r"hotjar\.com"), "Hotjar"),
    (re.compile(r"mixpanel\.com"), "Mixpanel"),
    (re.compile(r"segment\.com|segment\.io"), "Segment"),
    (re.compile(r"amplitude\.com"), "Amplitude"),
    (re.compile(r"posthog\.com"), "PostHog"),
    (re.compile(r"plausible\.io"), "Plausible"),
    (re.compile(r"fathom\.tools|usefathom\.com"), "Fathom"),
    (re.compile(r"intercom\.io|intercomcdn\.com"), "Intercom"),
    (re.compile(r"hs-scripts\.com|hubspot\.com"), "HubSpot"),
    (re.compile(r"linkedin\.com/insight|licdn\.com"), "LinkedIn Insight"),
    (re.compile(r"tiktok\.com/i18n/pixel"), "TikTok Pixel"),
    (re.compile(r"twitter\.com/i/adsct|t\.co/i/adsct"), "Twitter Pixel"),
    (re.compile(r"clarity\.ms"), "Microsoft Clarity"),
    (re.compile(r"sentry\.io|sentry-cdn\.com"), "Sentry"),
    (re.compile(r"datadog-rum|datadoghq"), "Datadog RUM"),
]

SCRIPT_SRC_RE = re.compile(r"""<script[^>]*\bsrc=["']([^"']+)""", re.IGNORECASE)


class TrackersCheck(BaseCheck):
    id = "hygiene.trackers"
    category = Category.HYGIENE
    name = "Third-party trackers"
    description = (
        "Inventories third-party analytics, ads, and tag-management scripts "
        "loaded by the page."
    )
    severity_when_failed = Severity.LOW
    weight = 0.25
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

        scripts = SCRIPT_SRC_RE.findall(page.body) if page.body else []
        detected: dict[str, list[str]] = {}
        for src in scripts:
            for pattern, label in TRACKER_PATTERNS:
                if pattern.search(src):
                    detected.setdefault(label, []).append(src)

        labels = sorted(detected.keys())
        evidence: list[dict[str, Any]] = [
            {"label": k, "sample_url": v[0]} for k, v in detected.items()
        ]

        if not labels:
            return CheckResult(
                check_id=self.id,
                status=Status.PASS,
                score=100,
                severity=Severity.INFO,
                observed_value="no third-party trackers detected",
                expected_value="informational",
                raw_data={"trackers": []},
            )
        if len(labels) > 10:
            return CheckResult(
                check_id=self.id,
                status=Status.WARN,
                score=60,
                severity=Severity.LOW,
                observed_value=f"{len(labels)} third-party trackers (high)",
                expected_value="ideally < 5",
                raw_data={"trackers": labels, "evidence": evidence},
                remediation_id=f"{self.id}.too-many",
            )
        return CheckResult(
            check_id=self.id,
            status=Status.PASS,
            score=100 if len(labels) <= 5 else 80,
            severity=Severity.INFO,
            observed_value=f"{len(labels)} tracker(s): {', '.join(labels)}",
            expected_value="informational",
            raw_data={"trackers": labels, "evidence": evidence},
        )


register(TrackersCheck())
