"""hygiene.og_assets — Open Graph + favicon presence.

Looks for og:title, og:description, og:image, og:url, twitter:card, and a
favicon link tag. Missing OG tags is the difference between a polished link
preview and a broken-looking one when the URL is shared.
"""

import re

from app.checks.base import BaseCheck, Category, CheckResult, ScanTarget, Severity, Status
from app.checks.registry import register

OG_TAGS = ["og:title", "og:description", "og:image", "og:url"]
TWITTER_TAGS = ["twitter:card"]

META_RE = re.compile(
    r"""<meta\s+[^>]*(?:property|name)\s*=\s*["']([^"']+)["'][^>]*\bcontent\s*=\s*["']([^"']*)["']""",
    re.IGNORECASE,
)
META_RE_REVERSED = re.compile(
    r"""<meta\s+[^>]*\bcontent\s*=\s*["']([^"']*)["'][^>]*(?:property|name)\s*=\s*["']([^"']+)["']""",
    re.IGNORECASE,
)
FAVICON_RE = re.compile(
    r"""<link\s+[^>]*\brel\s*=\s*["'][^"']*icon[^"']*["']""",
    re.IGNORECASE,
)


class OGAssetsCheck(BaseCheck):
    id = "hygiene.og_assets"
    category = Category.HYGIENE
    name = "Open Graph + favicon"
    description = "Verifies the page has Open Graph tags, twitter:card, and a favicon link."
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

        body = page.body or ""
        metas: dict[str, str] = {}
        for prop, content in META_RE.findall(body):
            metas[prop.lower()] = content
        for content, prop in META_RE_REVERSED.findall(body):
            metas.setdefault(prop.lower(), content)

        og_present = [t for t in OG_TAGS if t in metas]
        twitter_present = [t for t in TWITTER_TAGS if t in metas]
        has_favicon = bool(FAVICON_RE.search(body))

        # Scoring: 4 OG tags + 1 twitter tag + favicon = 6 signals.
        # 60% weight on OG (4 signals = 60), 20% twitter, 20% favicon.
        og_pct = len(og_present) / len(OG_TAGS)
        twitter_pct = len(twitter_present) / len(TWITTER_TAGS)
        favicon_pct = 1.0 if has_favicon else 0.0
        score = round(60 * og_pct + 20 * twitter_pct + 20 * favicon_pct)

        raw = {
            "og_present": og_present,
            "og_missing": [t for t in OG_TAGS if t not in metas],
            "twitter_present": twitter_present,
            "favicon": has_favicon,
        }

        if score >= 90:
            status = Status.PASS
        elif score >= 60:
            status = Status.WARN
        else:
            status = Status.FAIL

        return CheckResult(
            check_id=self.id,
            status=status,
            score=score,
            severity=Severity.LOW,
            observed_value=(
                f"{len(og_present)}/{len(OG_TAGS)} OG, "
                f"{len(twitter_present)}/{len(TWITTER_TAGS)} twitter, "
                f"favicon={'yes' if has_favicon else 'no'}"
            ),
            expected_value="all OG tags + twitter:card + favicon",
            raw_data=raw,
            remediation_id=None if score >= 90 else f"{self.id}.missing",
        )


register(OGAssetsCheck())
