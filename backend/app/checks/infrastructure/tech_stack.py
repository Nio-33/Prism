"""infrastructure.tech_stack — fingerprint server, framework, CMS, JS libs.

Lightweight Wappalyzer-style detection. We don't bundle the full Wappalyzer
ruleset (~2MB JSON, dozens of regexes per page) for v1 — that's a v1.1
addition. For now we run a curated set of high-signal checks: server header,
common framework headers, CMS meta tags, and a few JS-library global names.

This check is informational — score is always PASS unless the fetch fails.
The point is to surface what's running, not to grade it.
"""

import re
from typing import Any

from app.checks.base import BaseCheck, Category, CheckResult, ScanTarget, Severity, Status
from app.checks.registry import register

# Framework signatures by header name.
HEADER_SIGNATURES = [
    ("server", "cloudflare", "Cloudflare"),
    ("server", "nginx", "Nginx"),
    ("server", "apache", "Apache"),
    ("server", "caddy", "Caddy"),
    ("x-powered-by", "express", "Express"),
    ("x-powered-by", "php", "PHP"),
    ("x-powered-by", "next.js", "Next.js"),
    ("x-vercel-cache", "", "Vercel"),
    ("x-vercel-id", "", "Vercel"),
    ("x-nf-request-id", "", "Netlify"),
    ("x-amz-cf-id", "", "AWS CloudFront"),
    ("x-cache", "cloudfront", "AWS CloudFront"),
    ("x-fastly", "", "Fastly"),
    ("via", "fastly", "Fastly"),
    ("x-served-by", "fastly", "Fastly"),
]

# HTML body signatures (regex → label).
HTML_SIGNATURES = [
    (re.compile(r"wp-content/", re.IGNORECASE), "WordPress"),
    (re.compile(r'meta\s+name=["\']generator["\']\s+content=["\']wordpress', re.I), "WordPress"),
    (re.compile(r'meta\s+name=["\']generator["\']\s+content=["\']shopify', re.I), "Shopify"),
    (re.compile(r'meta\s+name=["\']generator["\']\s+content=["\']ghost', re.I), "Ghost"),
    (re.compile(r'meta\s+name=["\']generator["\']\s+content=["\']hugo', re.I), "Hugo"),
    (re.compile(r"_next/static/", re.IGNORECASE), "Next.js"),
    (re.compile(r"__NEXT_DATA__"), "Next.js"),
    (re.compile(r"__NUXT__"), "Nuxt"),
    (re.compile(r"data-reactroot|data-react-helmet"), "React"),
    (re.compile(r"ng-version="), "Angular"),
    (re.compile(r"data-vue-meta|__VUE_HMR_RUNTIME__"), "Vue"),
    (re.compile(r"svelte-"), "Svelte"),
    (re.compile(r"webflow"), "Webflow"),
    (re.compile(r"squarespace"), "Squarespace"),
    (re.compile(r"wix\.com"), "Wix"),
]


class TechStackCheck(BaseCheck):
    id = "infrastructure.tech_stack"
    category = Category.INFRASTRUCTURE
    name = "Tech stack"
    description = "Fingerprints the server, framework, and CMS via headers and HTML markers."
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

        detected: set[str] = set()
        evidence: list[dict[str, Any]] = []

        for header, needle, label in HEADER_SIGNATURES:
            value = page.header(header)
            if value is None:
                continue
            if needle == "" or needle.lower() in value.lower():
                detected.add(label)
                evidence.append({"label": label, "via": "header", "header": header, "value": value})

        body_lower = page.body.lower() if page.body else ""
        if body_lower:
            for pattern, label in HTML_SIGNATURES:
                if pattern.search(body_lower):
                    detected.add(label)
                    evidence.append({"label": label, "via": "html", "pattern": pattern.pattern})

        return CheckResult(
            check_id=self.id,
            status=Status.PASS,
            score=100,
            severity=Severity.INFO,
            observed_value=", ".join(sorted(detected)) if detected else "none detected",
            expected_value="informational",
            raw_data={"detected": sorted(detected), "evidence": evidence},
        )


register(TechStackCheck())
